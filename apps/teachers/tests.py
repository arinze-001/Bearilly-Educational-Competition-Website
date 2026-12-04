
import re
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.competition.models import Competition, CompetitionCategory
from apps.examinations.models import Examination, Question, AnswerOption
from apps.teachers.models import (
    TeacherProfile,
    TeacherExaminationAssignment,
    TeacherQuestionSubmission,
)


User = get_user_model()


class TeacherManagementAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            username="bearilly_admin",
            email="admin@bearilly.test",
            password="AdminSecure!2026",
            role="ADMIN",
        )

        self.student = User.objects.create_user(
            username="bearilly_student",
            email="student@bearilly.test",
            password="StudentSecure!2026",
            role="STUDENT",
        )

        self.teacher_user = User.objects.create_user(
            username="bearilly_teacher",
            email="teacher@bearilly.test",
            password="TeacherSecure!2026",
            role="TEACHER",
        )

        self.teacher = TeacherProfile.objects.create(
            user=self.teacher_user,
            employee_number="TCH-TEST000001",
            qualification="B.Ed",
            specialization="Mathematics",
            school_name="Bearilly International School",
        )

        self.teacher_url = "/api/v1/teachers/"
        self.my_profile_url = "/api/v1/teachers/my-profile/"

    def test_admin_can_list_teachers(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.teacher_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["employee_number"],
            "TCH-TEST000001",
        )

    def test_admin_can_create_teacher_account(self):
        self.client.force_authenticate(user=self.admin)

        payload = {
            "username": "new_bearilly_teacher",
            "password": "B3arilly!Teacher#2026",
            "first_name": "John",
            "last_name": "Teacher",
            "email": "john.teacher@bearilly.test",
            "phone_number": "+971500000001",
            "qualification": "M.Ed",
            "specialization": "Science",
            "school_name": "Bearilly International School",
        }

        response = self.client.post(
            self.teacher_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)

        created_user = User.objects.get(
            username="new_bearilly_teacher"
        )

        self.assertEqual(created_user.role, "TEACHER")
        self.assertTrue(
            created_user.check_password(payload["password"])
        )

        profile = TeacherProfile.objects.get(user=created_user)

        self.assertTrue(
            re.fullmatch(
                r"TCH-[A-F0-9]{10}",
                profile.employee_number,
            )
        )

        self.assertEqual(profile.qualification, "M.Ed")
        self.assertEqual(profile.specialization, "Science")

    def test_teacher_cannot_list_all_teachers(self):
        self.client.force_authenticate(user=self.teacher_user)

        response = self.client.get(self.teacher_url)

        self.assertEqual(response.status_code, 403)

    def test_teacher_cannot_create_another_teacher(self):
        self.client.force_authenticate(user=self.teacher_user)

        payload = {
            "username": "unauthorized_teacher",
            "password": "B3arilly!Teacher#2026",
            "first_name": "Unauthorized",
            "last_name": "User",
            "email": "unauthorized@bearilly.test",
        }

        response = self.client.post(
            self.teacher_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(
            User.objects.filter(
                username="unauthorized_teacher"
            ).exists()
        )

    def test_student_cannot_access_teacher_management(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.teacher_url)

        self.assertEqual(response.status_code, 403)

    def test_teacher_can_view_own_profile(self):
        self.client.force_authenticate(user=self.teacher_user)

        response = self.client.get(self.my_profile_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["employee_number"],
            self.teacher.employee_number,
        )
        self.assertEqual(response.data["user"]["role"], "TEACHER")

    def test_teacher_can_update_own_profile(self):
        self.client.force_authenticate(user=self.teacher_user)

        response = self.client.patch(
            self.my_profile_url,
            {
                "qualification": "Master of Education",
                "specialization": "Physics",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.teacher.refresh_from_db()

        self.assertEqual(
            self.teacher.qualification,
            "Master of Education",
        )
        self.assertEqual(
            self.teacher.specialization,
            "Physics",
        )

    def test_student_cannot_access_teacher_profile(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.my_profile_url)

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_access_teachers(self):
        response = self.client.get(self.teacher_url)

        self.assertEqual(response.status_code, 401)


class TeacherQuestionSubmissionAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        now = timezone.now()

        self.admin = User.objects.create_user(
            username="question_admin",
            email="questionadmin@bearilly.test",
            password="AdminSecure!2026",
            role="ADMIN",
        )

        self.teacher_user = User.objects.create_user(
            username="question_teacher",
            email="questionteacher@bearilly.test",
            password="TeacherSecure!2026",
            role="TEACHER",
        )

        self.other_teacher_user = User.objects.create_user(
            username="other_question_teacher",
            email="otherteacher@bearilly.test",
            password="TeacherSecure!2026",
            role="TEACHER",
        )

        self.student = User.objects.create_user(
            username="question_student",
            email="questionstudent@bearilly.test",
            password="StudentSecure!2026",
            role="STUDENT",
        )

        self.teacher = TeacherProfile.objects.create(
            user=self.teacher_user,
            employee_number="TCH-QUESTION001",
            qualification="B.Ed",
            specialization="Mathematics",
            school_name="Bearilly International School",
        )

        self.other_teacher = TeacherProfile.objects.create(
            user=self.other_teacher_user,
            employee_number="TCH-QUESTION002",
            qualification="B.Ed",
            specialization="Science",
            school_name="Bearilly International School",
        )

        self.competition = Competition.objects.create(
            name="BEARILLY Question Test",
            slug="bearilly-question-test",
            description="Teacher question submission tests.",
            start_date=now + timedelta(days=10),
            end_date=now + timedelta(days=20),
            registration_start=now - timedelta(days=2),
            registration_end=now + timedelta(days=5),
            status=Competition.Status.REGISTRATION_OPEN,
            is_published=True,
        )

        self.category = CompetitionCategory.objects.create(
            competition=self.competition,
            level=CompetitionCategory.Level.SENIOR_SECONDARY,
            minimum_questions=40,
            examination_duration_minutes=60,
            pass_mark_percentage=50,
            is_active=True,
        )

        self.examination = Examination.objects.create(
            competition_category=self.category,
            title="BEARILLY Senior Secondary Mathematics",
            description="Question submission test examination.",
            total_questions=40,
            duration_minutes=60,
            is_published=True,
            answer_release_delay_hours=24,
        )

        TeacherExaminationAssignment.objects.create(
            teacher=self.teacher,
            examination=self.examination,
        )

        self.list_url = "/api/v1/teachers/question-submissions/"

        self.review_url = (
            "/api/v1/teachers/admin/question-submissions/"
        )

        self.payload = {
            "examination": self.examination.id,
            "question_text": "What is 12 multiplied by 8?",
            "explanation": "12 multiplied by 8 equals 96.",
            "difficulty": "MEDIUM",
            "marks": 1,
            "options": [
                {
                    "option_label": "A",
                    "option_text": "84",
                    "is_correct": False,
                },
                {
                    "option_label": "B",
                    "option_text": "96",
                    "is_correct": True,
                },
                {
                    "option_label": "C",
                    "option_text": "108",
                    "is_correct": False,
                },
                {
                    "option_label": "D",
                    "option_text": "112",
                    "is_correct": False,
                },
            ],
        }

    def create_submission(self):
        self.client.force_authenticate(user=self.teacher_user)

        response = self.client.post(
            self.list_url,
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)

        return response.data["id"]

    def submit_for_review(self, submission_id):
        return self.client.post(
            f"{self.list_url}{submission_id}/submit/",
            {},
            format="json",
        )

    def test_teacher_can_create_question_draft(self):
        self.client.force_authenticate(user=self.teacher_user)

        response = self.client.post(
            self.list_url,
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["status"], "DRAFT")
        self.assertEqual(
            TeacherQuestionSubmission.objects.count(),
            1,
        )

    def test_teacher_can_submit_question_for_review(self):
        submission_id = self.create_submission()

        response = self.submit_for_review(submission_id)

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(
            response.data["status"],
            "PENDING_REVIEW",
        )

    def test_student_cannot_create_teacher_question(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(
            self.list_url,
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            TeacherQuestionSubmission.objects.count(),
            0,
        )

    def test_unassigned_teacher_cannot_create_question(self):
        self.client.force_authenticate(
            user=self.other_teacher_user
        )

        response = self.client.post(
            self.list_url,
            self.payload,
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            TeacherQuestionSubmission.objects.count(),
            0,
        )

    def test_admin_can_approve_submitted_question(self):
        submission_id = self.create_submission()

        submit_response = self.submit_for_review(submission_id)

        self.assertEqual(
            submit_response.status_code,
            200,
            submit_response.data,
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            f"{self.review_url}{submission_id}/review/",
            {
                "decision": "APPROVE",
                "feedback": "Question approved.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], "APPROVED")
        self.assertIsNotNone(response.data["approved_question_id"])

        official_question = Question.objects.get(
            pk=response.data["approved_question_id"]
        )

        self.assertEqual(
            official_question.question_text,
            self.payload["question_text"],
        )

        options = AnswerOption.objects.filter(
            question=official_question
        )

        self.assertEqual(options.count(), 4)
        self.assertEqual(
            options.filter(is_correct=True).count(),
            1,
        )

    def test_admin_can_reject_question_with_feedback(self):
        submission_id = self.create_submission()

        self.submit_for_review(submission_id)

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            f"{self.review_url}{submission_id}/review/",
            {
                "decision": "REJECT",
                "feedback": "Please improve the question wording.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["status"], "REJECTED")
        self.assertEqual(
            response.data["review_feedback"],
            "Please improve the question wording.",
        )

        self.assertEqual(Question.objects.count(), 0)

    def test_teacher_cannot_review_question_submission(self):
        submission_id = self.create_submission()
        self.submit_for_review(submission_id)

        self.client.force_authenticate(user=self.teacher_user)

        response = self.client.post(
            f"{self.review_url}{submission_id}/review/",
            {
                "decision": "APPROVE",
                "feedback": "Approved.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(Question.objects.count(), 0)

    def test_teacher_cannot_access_another_teachers_submission(self):
        submission_id = self.create_submission()

        self.client.force_authenticate(
            user=self.other_teacher_user
        )

        response = self.client.get(
            f"{self.list_url}{submission_id}/"
        )

        self.assertEqual(response.status_code, 404)

    def test_admin_cannot_review_unsubmitted_draft(self):
        submission_id = self.create_submission()

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            f"{self.review_url}{submission_id}/review/",
            {
                "decision": "APPROVE",
                "feedback": "Approved.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Question.objects.count(), 0)
