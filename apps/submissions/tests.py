
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.competition.models import Competition
from apps.students.models import StudentProfile
from apps.submissions.models import (
    VideoSubmission,
    AIVideoAssessment,
    VideoReviewLog,
)
from apps.submissions.services import (
    create_video_submission,
    submit_video_submission,
    prepare_ai_video_assessment,
    record_ai_video_assessment,
    VideoSubmissionServiceError,
)

User = get_user_model()


class VideoSubmissionTestBase(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.student = User.objects.create_user(
            username="submission_student",
            email="student@example.com",
            password="StrongPass123!",
            role="STUDENT",
        )

        self.other_student = User.objects.create_user(
            username="other_student",
            email="other@example.com",
            password="StrongPass123!",
            role="STUDENT",
        )

        self.admin = User.objects.create_user(
            username="submission_admin",
            email="admin@example.com",
            password="StrongPass123!",
            role="ADMIN",
            is_staff=True,
        )

        self.student_profile = StudentProfile.objects.create(
            user=self.student,
            registration_number="BEAR-TEST-001",
            school_name="Test School",
            class_level="Primary 5",
            competition_category="PRIMARY_SENIOR",
        )

        self.other_student_profile = StudentProfile.objects.create(
            user=self.other_student,
            registration_number="BEAR-TEST-002",
            school_name="Other School",
            class_level="Primary 5",
            competition_category="PRIMARY_SENIOR",
        )

        self.competition = Competition.objects.create(
            name="BEARILLY Test Competition",
            slug="bearilly-test-competition",
            is_published=True,
        )

        self.unpublished_competition = Competition.objects.create(
            name="Unpublished Competition",
            slug="unpublished-competition",
            is_published=False,
        )

    def create_submission(self, student=None):
        student = student or self.student

        return create_video_submission(
            student_user=student,
            competition_id=self.competition.id,
            title="My Competition Video",
            description="A test video submission.",
            external_video_url="https://example.com/video.mp4",
            duration_seconds=120,
        )

    def move_submission_to_under_review(self, submission):
        submission.status = VideoSubmission.Status.UNDER_REVIEW
        submission.save(update_fields=["status"])
        return submission


class VideoSubmissionModelTests(VideoSubmissionTestBase):

    def test_student_profile_exists(self):
        self.assertEqual(
            self.student_profile.user,
            self.student,
        )

    def test_video_submission_can_be_created(self):
        submission = self.create_submission()

        self.assertEqual(
            submission.status,
            VideoSubmission.Status.DRAFT,
        )
        self.assertEqual(submission.student, self.student_profile)
        self.assertEqual(submission.competition, self.competition)

    def test_submission_string_representation(self):
        submission = self.create_submission()

        self.assertIn(
            "My Competition Video",
            str(submission),
        )

    def test_ai_assessment_is_unique_per_submission(self):
        submission = self.create_submission()

        assessment = AIVideoAssessment.objects.create(
            submission=submission,
            decision=AIVideoAssessment.Decision.PENDING,
        )

        self.assertEqual(
            submission.ai_assessment,
            assessment,
        )


class VideoSubmissionServiceTests(VideoSubmissionTestBase):

    def test_submission_requires_published_competition(self):
        with self.assertRaises(VideoSubmissionServiceError):
            create_video_submission(
                student_user=self.student,
                competition_id=self.unpublished_competition.id,
                title="Unpublished Competition Entry",
                external_video_url="https://example.com/video.mp4",
            )

    def test_submission_requires_exactly_one_video_source(self):
        with self.assertRaises(VideoSubmissionServiceError):
            create_video_submission(
                student_user=self.student,
                competition_id=self.competition.id,
                title="Missing Video Source",
            )

    def test_student_can_submit_own_draft(self):
        submission = self.create_submission()

        submitted = submit_video_submission(
            submission_id=submission.id,
            student_user=self.student,
        )

        self.assertEqual(
            submitted.status,
            VideoSubmission.Status.SUBMITTED,
        )
        self.assertIsNotNone(submitted.submitted_at)

    def test_student_cannot_submit_another_students_video(self):
        submission = self.create_submission()

        with self.assertRaises(VideoSubmissionServiceError):
            submit_video_submission(
                submission_id=submission.id,
                student_user=self.other_student,
            )

    def test_ai_assessment_can_be_prepared_after_submission(self):
        submission = self.create_submission()

        submit_video_submission(
            submission_id=submission.id,
            student_user=self.student,
        )

        result = prepare_ai_video_assessment(
            submission_id=submission.id,
        )

        submission.refresh_from_db()

        self.assertEqual(
            submission.status,
            VideoSubmission.Status.AI_PROCESSING,
        )
        self.assertTrue(
            AIVideoAssessment.objects.filter(
                submission=submission
            ).exists()
        )
        self.assertIsNotNone(result)

    def test_ai_result_moves_submission_to_human_review(self):
        submission = self.create_submission()

        submit_video_submission(
            submission_id=submission.id,
            student_user=self.student,
        )

        prepare_ai_video_assessment(
            submission_id=submission.id,
        )

        assessment = record_ai_video_assessment(
            submission_id=submission.id,
            decision=AIVideoAssessment.Decision.QUALIFIED,
            provider="Test AI Provider",
            model_version="1.0",
            score="85.50",
            assessment_details={"test": True},
        )

        submission.refresh_from_db()

        self.assertEqual(
            submission.status,
            VideoSubmission.Status.UNDER_REVIEW,
        )
        self.assertEqual(assessment.score, 85.50)
        self.assertEqual(
            assessment.decision,
            AIVideoAssessment.Decision.QUALIFIED,
        )
        self.assertTrue(
            VideoReviewLog.objects.filter(
                submission=submission,
                new_status=VideoSubmission.Status.UNDER_REVIEW,
            ).exists()
        )


class VideoSubmissionAPITests(VideoSubmissionTestBase):

    def test_unauthenticated_user_cannot_access_submissions(self):
        response = self.client.get("/api/v1/submissions/")

        self.assertIn(response.status_code, [401, 403])

    def test_student_can_create_video_submission(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            "/api/v1/submissions/",
            {
                "competition_id": self.competition.id,
                "title": "API Video Submission",
                "external_video_url": "https://example.com/video.mp4",
                "duration_seconds": 90,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            VideoSubmission.objects.filter(
                student=self.student_profile,
                title="API Video Submission",
            ).exists()
        )

    def test_student_cannot_create_submission_for_unpublished_competition(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            "/api/v1/submissions/",
            {
                "competition_id": self.unpublished_competition.id,
                "title": "Unpublished Entry",
                "external_video_url": "https://example.com/video.mp4",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_submission_requires_one_video_source(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            "/api/v1/submissions/",
            {
                "competition_id": self.competition.id,
                "title": "No Video Source",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

    def test_student_list_only_returns_own_submissions(self):
        own_submission = self.create_submission(self.student)
        self.create_submission(self.other_student)

        self.client.force_authenticate(user=self.student)

        response = self.client.get("/api/v1/submissions/")

        self.assertEqual(response.status_code, 200)

        returned_ids = {
            item["id"] for item in response.data
        }

        self.assertIn(own_submission.id, returned_ids)
        self.assertEqual(len(returned_ids), 1)

    def test_student_cannot_view_another_students_submission(self):
        submission = self.create_submission(self.other_student)

        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            f"/api/v1/submissions/{submission.id}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_student_can_submit_own_video(self):
        submission = self.create_submission()

        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            f"/api/v1/submissions/{submission.id}/submit/"
        )

        self.assertEqual(response.status_code, 200)

        submission.refresh_from_db()

        self.assertEqual(
            submission.status,
            VideoSubmission.Status.SUBMITTED,
        )

    def test_non_administrator_cannot_access_admin_submission_list(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            "/api/v1/submissions/admin/submissions/"
        )

        self.assertEqual(response.status_code, 403)

    def test_administrator_can_prepare_ai_assessment(self):
        submission = self.create_submission()

        submit_video_submission(
            submission_id=submission.id,
            student_user=self.student,
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            f"/api/v1/submissions/admin/submissions/{submission.id}/prepare-ai/"
        )

        self.assertEqual(response.status_code, 200)

        submission.refresh_from_db()

        self.assertEqual(
            submission.status,
            VideoSubmission.Status.AI_PROCESSING,
        )

    def test_administrator_can_record_ai_result(self):
        submission = self.create_submission()

        submit_video_submission(
            submission_id=submission.id,
            student_user=self.student,
        )

        prepare_ai_video_assessment(
            submission_id=submission.id,
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            f"/api/v1/submissions/admin/submissions/{submission.id}/ai-result/",
            {
                "decision": "QUALIFIED",
                "provider": "Test Provider",
                "model_version": "1.0",
                "score": "90.00",
                "assessment_details": {"reviewed": True},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        submission.refresh_from_db()

        self.assertEqual(
            submission.status,
            VideoSubmission.Status.UNDER_REVIEW,
        )

    def test_student_cannot_human_review_video(self):
        submission = self.create_submission()
        self.move_submission_to_under_review(submission)

        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            f"/api/v1/submissions/admin/submissions/{submission.id}/review/",
            {
                "decision": "APPROVED",
                "feedback": "Test approval",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_administrator_can_approve_video_submission(self):
        submission = self.create_submission()
        self.move_submission_to_under_review(submission)

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            f"/api/v1/submissions/admin/submissions/{submission.id}/review/",
            {
                "decision": "APPROVED",
                "feedback": "Video approved.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        submission.refresh_from_db()

        self.assertEqual(
            submission.status,
            VideoSubmission.Status.APPROVED,
        )
        self.assertEqual(submission.reviewed_by, self.admin)
        self.assertEqual(
            submission.reviewer_feedback,
            "Video approved.",
        )

        self.assertTrue(
            VideoReviewLog.objects.filter(
                submission=submission,
                reviewer=self.admin,
                new_status=VideoSubmission.Status.APPROVED,
            ).exists()
        )

    def test_non_administrator_cannot_access_review_logs(self):
        submission = self.create_submission()

        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            f"/api/v1/submissions/admin/submissions/{submission.id}/review-logs/"
        )

        self.assertEqual(response.status_code, 403)


    def test_admin_without_staff_status_cannot_access_admin_submission_list(self):
        non_staff_admin = User.objects.create_user(
            username="non_staff_submission_admin",
            email="nonstaffadmin@example.com",
            password="StrongPass123!",
            role="ADMIN",
            is_staff=False,
        )

        self.client.force_authenticate(user=non_staff_admin)

        response = self.client.get(
            "/api/v1/submissions/admin/submissions/"
        )

        self.assertEqual(response.status_code, 403)

    def test_staff_without_admin_role_cannot_access_admin_submission_list(self):
        staff_user = User.objects.create_user(
            username="submission_staff",
            email="staff@example.com",
            password="StrongPass123!",
            role="STAFF",
            is_staff=True,
        )

        self.client.force_authenticate(user=staff_user)

        response = self.client.get(
            "/api/v1/submissions/admin/submissions/"
        )

        self.assertEqual(response.status_code, 403)
