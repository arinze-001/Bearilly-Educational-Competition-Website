from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from decimal import Decimal
from io import StringIO
from urllib.parse import parse_qs, urlparse
from unittest.mock import MagicMock, patch

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient

from apps.core.models import (
    AcademicCategory,
    Exam,
    ExamAttempt,
    Notification,
    Product,
    ProductOrderRequest,
    ProductSupport,
    Prize,
    Question,
    StudentClass,
    User,
    VideoSubmission,
)


def make_profile_picture(name="profile.png", image_format="PNG"):
    buffer = BytesIO()
    Image.new("RGB", (2, 2), color=(18, 54, 86)).save(
        buffer,
        format=image_format,
    )
    content_types = {
        "JPEG": "image/jpeg",
        "PNG": "image/png",
        "WEBP": "image/webp",
        "GIF": "image/gif",
    }
    return SimpleUploadedFile(
        name,
        buffer.getvalue(),
        content_type=content_types[image_format],
    )


class CoreModelTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="student",
            email="student@example.test",
            password="test-password-123",
            student_class=StudentClass.PRIMARY_3,
            academic_category=AcademicCategory.PRIMARY,
        )
        self.exam = Exam.objects.create(
            subject="Science",
            academic_category=AcademicCategory.PRIMARY,
            duration_minutes=30,
        )

    def test_competition_ids_are_generated_and_unique(self):
        second_student = User.objects.create_user(
            username="second",
            email="second@example.test",
            password="test-password-123",
        )

        self.assertRegex(
            self.student.competition_id,
            r"^BEC-\d{4}-[A-Z0-9]{4}$",
        )
        self.assertRegex(
            second_student.competition_id,
            r"^BEC-\d{4}-[A-Z0-9]{4}$",
        )
        self.assertNotEqual(
            self.student.competition_id,
            second_student.competition_id,
        )

    def test_student_can_attempt_exam_only_once(self):
        ExamAttempt.objects.create(student=self.student, exam=self.exam)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ExamAttempt.objects.create(student=self.student, exam=self.exam)

    def test_video_scores_are_limited_by_database_constraints(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                VideoSubmission.objects.create(
                    student=self.student,
                    video_url_or_file="https://example.test/video.mp4",
                    ai_score=Decimal("101"),
                )

    def test_parent_consent_is_non_nullable_and_defaults_to_false(self):
        self.assertFalse(self.student.parent_consent)
        self.assertFalse(User._meta.get_field("parent_consent").null)

    def test_created_superusers_receive_the_admin_role(self):
        admin = User.objects.create_superuser(
            username="site-admin",
            email="site-admin@example.test",
            password="test-password-123",
        )

        self.assertEqual(admin.role, User.Role.ADMIN)


class DemoSeedCommandTests(TestCase):
    def test_seed_command_is_idempotent_and_creates_requested_demo_data(self):
        call_command(
            "seed_demo_data",
            "--allow-non-debug",
            stdout=StringIO(),
        )
        call_command(
            "seed_demo_data",
            "--allow-non-debug",
            stdout=StringIO(),
        )

        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(Exam.objects.count(), 1)
        exam = Exam.objects.get()
        self.assertEqual(exam.questions.count(), 5)
        self.assertEqual(Prize.objects.count(), 2)
        self.assertEqual(
            User.objects.get(username="demo-admin").role,
            User.Role.ADMIN,
        )
        self.assertEqual(
            User.objects.get(username="demo-primary3").student_class,
            StudentClass.PRIMARY_3,
        )
        self.assertEqual(
            User.objects.get(username="demo-ss3").student_class,
            StudentClass.SS_3,
        )
        self.assertTrue(User.objects.get(username="demo-admin").is_superuser)


class CoreApiTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="api-student",
            email="api-student@example.test",
            password="test-password-123",
        )
        self.exam = Exam.objects.create(
            subject="Science",
            academic_category=AcademicCategory.PRIMARY,
            duration_minutes=30,
        )
        self.questions = [
            Question.objects.create(
                exam=self.exam,
                question_text=f"Question {index}",
                option_a="A",
                option_b="B",
                option_c="C",
                option_d="D",
                correct_option=option,
            )
            for index, option in enumerate(("A", "B", "C", "D", "A"))
        ]
        self.client = APIClient()
        self.client.force_authenticate(user=self.student)

    def test_login_and_profile_work_with_the_new_user_model(self):
        client = APIClient()

        response = client.post(
            "/api/v1/accounts/login/",
            {"username": "api-student", "password": "test-password-123"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["role"], User.Role.STUDENT)
        client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['access']}"
        )

        profile_response = client.get("/api/v1/accounts/profile/")
        self.assertEqual(profile_response.status_code, 200)
        self.assertEqual(profile_response.data["role"], User.Role.STUDENT)

    def test_student_cannot_set_grand_finale_qualification_in_profile(self):
        response = self.client.patch(
            "/api/v1/accounts/profile/",
            {"qualified_for_finale": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["qualified_for_finale"])
        self.student.refresh_from_db()
        self.assertFalse(self.student.qualified_for_finale)

    def test_student_and_admin_can_manage_only_their_own_picture(self):
        other_student = User.objects.create_user(
            username="other-picture-student",
            email="other-picture-student@example.test",
            password="test-password-123",
        )
        admin = User.objects.create_superuser(
            username="picture-admin",
            email="picture-admin@example.test",
            password="test-password-123",
        )

        with TemporaryDirectory() as media_root:
            with override_settings(MEDIA_ROOT=media_root):
                student_upload = self.client.patch(
                    "/api/v1/accounts/profile/",
                    {"profile_picture": make_profile_picture()},
                    format="multipart",
                )
                self.assertEqual(student_upload.status_code, 200)
                self.assertNotIn("profile_picture", student_upload.data)
                self.assertTrue(
                    student_upload.data["profile_picture_url"].endswith(
                        "/api/v1/accounts/profile/picture/"
                    )
                )

                student_picture = self.client.get(
                    "/api/v1/accounts/profile/picture/"
                )
                self.assertEqual(student_picture.status_code, 200)
                self.assertEqual(
                    b"".join(student_picture.streaming_content),
                    make_profile_picture().read(),
                )

                other_client = APIClient()
                other_client.force_authenticate(user=other_student)
                self.assertEqual(
                    other_client.get(
                        "/api/v1/accounts/profile/picture/"
                    ).status_code,
                    404,
                )

                admin_client = APIClient()
                admin_client.force_authenticate(user=admin)
                admin_upload = admin_client.patch(
                    "/api/v1/accounts/profile/",
                    {"profile_picture": make_profile_picture("admin.png")},
                    format="multipart",
                )
                self.assertEqual(admin_upload.status_code, 200)
                self.assertEqual(
                    admin_client.get(
                        "/api/v1/accounts/profile/picture/"
                    ).status_code,
                    200,
                )

                self.student.refresh_from_db()
                original_picture = self.student.profile_picture.name
                admin_update = admin_client.patch(
                    f"/api/v1/admin/users/{self.student.pk}/",
                    {"profile_picture": make_profile_picture("admin.png")},
                    format="multipart",
                )
                self.assertEqual(admin_update.status_code, 400)
                self.student.refresh_from_db()
                self.assertEqual(
                    self.student.profile_picture.name,
                    original_picture,
                )

    def test_profile_picture_validation_checks_real_format_and_size(self):
        invalid_format = self.client.patch(
            "/api/v1/accounts/profile/",
            {"profile_picture": make_profile_picture("profile.gif", "GIF")},
            format="multipart",
        )
        self.assertEqual(invalid_format.status_code, 400)

        valid_png = make_profile_picture()
        content = valid_png.read()
        content += b"\0" * (5 * 1024 * 1024 + 1 - len(content))
        too_large = SimpleUploadedFile(
            "large.png",
            content,
            content_type="image/png",
        )
        oversized = self.client.patch(
            "/api/v1/accounts/profile/",
            {"profile_picture": too_large},
            format="multipart",
        )
        self.assertEqual(oversized.status_code, 400)

    def test_registration_requires_parent_consent(self):
        registration = {
            "username": "new-student",
            "email": "new-student@example.test",
            "first_name": "New",
            "last_name": "Student",
            "password": "J9#r3mV7!aP2x",
            "password_confirm": "J9#r3mV7!aP2x",
            "date_of_birth": "2014-05-01",
            "school_name": "Community Primary School",
            "student_class": StudentClass.PRIMARY_3,
            "academic_category": AcademicCategory.PRIMARY,
            "favorite_subject": "Science",
            "parent_name": "A Parent",
            "parent_phone": "+2348012345678",
            "parent_consent": False,
        }
        response = APIClient().post(
            "/api/v1/accounts/register/",
            registration,
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("parent_consent", response.data)

        registration["parent_consent"] = True
        response = APIClient().post(
            "/api/v1/accounts/register/",
            registration,
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            User.objects.get(username="new-student").role,
            User.Role.STUDENT,
        )

    def test_registration_requires_student_and_parent_profile_details(self):
        registration = {
            "username": "incomplete-student",
            "email": "incomplete-student@example.test",
            "password": "J9#r3mV7!aP2x",
            "password_confirm": "J9#r3mV7!aP2x",
            "parent_consent": True,
        }
        response = APIClient().post(
            "/api/v1/accounts/register/",
            registration,
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        for field in (
            "date_of_birth",
            "first_name",
            "last_name",
            "school_name",
            "student_class",
            "academic_category",
            "favorite_subject",
            "parent_name",
            "parent_phone",
        ):
            self.assertIn(field, response.data)

    def test_registration_rejects_class_and_academic_category_mismatch(self):
        registration = {
            "username": "mismatched-student",
            "email": "mismatched-student@example.test",
            "first_name": "Mismatch",
            "last_name": "Student",
            "password": "J9#r3mV7!aP2x",
            "password_confirm": "J9#r3mV7!aP2x",
            "date_of_birth": "2014-05-01",
            "school_name": "Community School",
            "student_class": StudentClass.SS_3,
            "academic_category": AcademicCategory.PRIMARY,
            "favorite_subject": "Science",
            "parent_name": "A Parent",
            "parent_phone": "+2348012345678",
            "parent_consent": True,
        }
        response = APIClient().post(
            "/api/v1/accounts/register/",
            registration,
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("academic_category", response.data)

    def test_exam_questions_never_expose_correct_options(self):
        response = APIClient().get(
            f"/api/v1/examinations/{self.exam.pk}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data["questions"]), 5)
        for question in response.data["questions"]:
            self.assertNotIn("correct_option", question)

    def test_submission_grades_server_side_advances_and_blocks_repeats(self):
        prize = Prize.objects.create(
            title="Stage 1 reward",
            description="Reward for stage one.",
            unlocked_at_stage=1,
        )
        locked_claim = self.client.post(
            f"/api/v1/prizes/{prize.pk}/claim/",
            {},
            format="json",
        )
        self.assertEqual(locked_claim.status_code, 400)
        answers = [
            {
                "question_id": question.pk,
                "selected_option": (
                    question.correct_option
                    if index < 3
                    else ("B" if question.correct_option != "B" else "A")
                ),
            }
            for index, question in enumerate(self.questions)
        ]

        response = self.client.post(
            f"/api/v1/examinations/{self.exam.pk}/submit/",
            {"answers": answers},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["score"], "60.00")
        self.assertTrue(response.data["passed"])
        self.student.refresh_from_db()
        self.assertEqual(self.student.current_stage, 2)
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.student,
                notification_type=Notification.Type.STAGE_PASSED,
            ).count(),
            1,
        )
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.student,
                notification_type=Notification.Type.PRIZE_UNLOCKED,
            ).count(),
            1,
        )

        claim_response = self.client.post(
            f"/api/v1/prizes/{prize.pk}/claim/",
            {},
            format="json",
        )
        self.assertEqual(claim_response.status_code, 200)

        duplicate_response = self.client.post(
            f"/api/v1/examinations/{self.exam.pk}/submit/",
            {"answers": answers},
            format="json",
        )
        self.assertEqual(duplicate_response.status_code, 409)

    def test_student_cannot_read_or_modify_admin_endpoints(self):
        paths = (
            "",
            "users",
            "exams",
            "questions",
            "attempts",
            "prizes",
            "videos",
            "products",
            "notifications",
            "winners",
        )
        for endpoint in paths:
            with self.subTest(endpoint=endpoint):
                path = (
                    "/api/v1/admin/"
                    if not endpoint
                    else f"/api/v1/admin/{endpoint}/"
                )
                response = self.client.get(path)
                self.assertEqual(response.status_code, 403)

        self.assertEqual(
            self.client.post(
                "/api/v1/admin/exams/",
                {
                    "subject": "Unauthorized",
                    "academic_category": "Primary",
                    "duration_minutes": 10,
                },
                format="json",
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.patch(
                "/api/v1/admin/videos/1/",
                {"review_status": "confirmed"},
                format="json",
            ).status_code,
            403,
        )

    def test_profile_updates_cannot_escalate_role_or_stage(self):
        response = self.client.patch(
            "/api/v1/accounts/profile/",
            {
                "role": "admin",
                "is_staff": True,
                "is_superuser": True,
                "current_stage": 4,
                "parent_consent": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.student.refresh_from_db()
        self.assertEqual(self.student.role, User.Role.STUDENT)
        self.assertFalse(self.student.is_staff)
        self.assertFalse(self.student.is_superuser)
        self.assertEqual(self.student.current_stage, 1)

    @override_settings(GEMINI_API_KEY="")
    def test_video_files_are_only_available_to_owner_or_admin(self):
        owner = self.student
        owner.current_stage = 2
        owner.save(update_fields=["current_stage"])
        stage_two_prize = Prize.objects.create(
            title="Stage 2 reward",
            unlocked_at_stage=2,
        )
        other_student = User.objects.create_user(
            username="other-student",
            email="other-student@example.test",
            password="test-password-123",
        )
        admin = User.objects.create_superuser(
            username="video-admin",
            email="video-admin@example.test",
            password="test-password-123",
        )

        with TemporaryDirectory() as media_root:
            storage_path = Path("video_submissions") / "private.mp4"
            file_path = Path(media_root) / storage_path
            file_path.parent.mkdir(parents=True)
            file_path.write_bytes(b"private-video")
            submission = VideoSubmission.objects.create(
                student=owner,
                video_url_or_file=storage_path.as_posix(),
            )
            VideoSubmission.objects.create(
                student=other_student,
                video_url_or_file="https://video.example.test/other.mp4",
            )

            with override_settings(MEDIA_ROOT=media_root):
                owner_client = APIClient()
                owner_client.force_authenticate(user=owner)
                upload = owner_client.post(
                    "/api/v1/submissions/",
                    {
                        "video_url_or_file": SimpleUploadedFile(
                            "new-video.mp4",
                            b"uploaded-video",
                            content_type="video/mp4",
                        ),
                        "pitch_transcript": (
                            "I want to improve education in my community "
                            "because better learning will help children."
                        ),
                        "student": other_student.pk,
                        "admin_score": "100.00",
                        "review_status": "confirmed",
                    },
                    format="multipart",
                )
                self.assertEqual(upload.status_code, 201)
                uploaded_video = VideoSubmission.objects.get(pk=upload.data["id"])
                self.assertEqual(uploaded_video.student_id, owner.pk)
                self.assertIsNone(uploaded_video.admin_score)
                self.assertEqual(uploaded_video.review_status, "pending")

                owner_list = owner_client.get("/api/v1/submissions/")
                self.assertEqual(len(owner_list.data), 2)
                self.assertTrue(
                    any(
                        f"/api/v1/submissions/{submission.pk}/video/"
                        in item["video_url_or_file"]
                        for item in owner_list.data
                    )
                )
                own_file = owner_client.get(
                    f"/api/v1/submissions/{submission.pk}/video/"
                )
                self.assertEqual(own_file.status_code, 200)
                self.assertEqual(b"".join(own_file.streaming_content), b"private-video")

                other_client = APIClient()
                other_client.force_authenticate(user=other_student)
                other_list = other_client.get("/api/v1/submissions/")
                self.assertEqual(len(other_list.data), 1)
                denied_file = other_client.get(
                    f"/api/v1/submissions/{submission.pk}/video/"
                )
                self.assertEqual(denied_file.status_code, 404)
                public_media = other_client.get(
                    "/media/video_submissions/private.mp4"
                )
                self.assertEqual(public_media.status_code, 404)

                admin_client = APIClient()
                admin_client.force_authenticate(user=admin)
                admin_list = admin_client.get("/api/v1/admin/videos/")
                self.assertEqual(admin_list.status_code, 200)
                self.assertEqual(len(admin_list.data), 3)
                review = admin_client.patch(
                    f"/api/v1/admin/videos/{submission.pk}/",
                    {
                        "review_status": "confirmed",
                        "admin_score": "88.00",
                        "qualified_stage_3": True,
                    },
                    format="json",
                )
                self.assertEqual(review.status_code, 200)
                submission.refresh_from_db()
                self.assertEqual(submission.review_status, "confirmed")
                self.assertEqual(submission.admin_score, Decimal("88.00"))
                owner.refresh_from_db()
                self.assertEqual(owner.current_stage, 3)
                self.assertTrue(
                    Notification.objects.filter(
                        recipient=owner,
                        notification_type=Notification.Type.ADMIN_VIDEO_RESULT,
                    ).exists()
                )
                self.assertTrue(
                    Notification.objects.filter(
                        recipient=owner,
                        title="Stage 3 unlocked",
                    ).exists()
                )
                self.assertTrue(
                    Notification.objects.filter(
                        recipient=owner,
                        notification_type=Notification.Type.PRIZE_UNLOCKED,
                        title="Stage 2 prizes unlocked",
                    ).exists()
                )
                prize_claim = owner_client.post(
                    f"/api/v1/prizes/{stage_two_prize.pk}/claim/",
                    {},
                    format="json",
                )
                self.assertEqual(prize_claim.status_code, 200)

    def test_video_submissions_require_stage_two_and_evaluate_pitch_only(self):
        blocked = self.client.post(
            "/api/v1/submissions/",
            {
                "video_url_or_file": "https://video.example.test/pitch.mp4",
                "pitch_transcript": "My idea is to reduce waste.",
            },
            format="json",
        )
        self.assertEqual(blocked.status_code, 403)

        self.student.current_stage = 2
        self.student.save(update_fields=["current_stage"])
        client_instance = MagicMock()
        client_context = MagicMock()
        client_context.__enter__.return_value = client_instance
        client_instance.interactions.create.return_value.output_text = (
            '{"score": 82, "explanation": "A clear solution with useful impact."}'
        )

        with (
            override_settings(
                GEMINI_API_KEY="test-key",
                GEMINI_MODEL="gemini-3.5-flash-lite",
            ),
            patch(
                "apps.core.services.ai_evaluation.genai.Client",
                return_value=client_context,
            ),
        ):
            response = self.client.post(
                "/api/v1/submissions/",
                {
                    "video_url_or_file": (
                        "https://video.example.test/private-pitch.mp4"
                    ),
                    "pitch_transcript": (
                        "I want to reduce waste in my community because "
                        "recycling will help keep our water clean."
                    ),
                },
                format="json",
            )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["ai_score"], "82.00")
        self.assertEqual(response.data["review_status"], "pending")
        provider_input = client_instance.interactions.create.call_args.kwargs[
            "input"
        ]
        self.assertIn("reduce waste", provider_input)
        self.assertNotIn("private-pitch.mp4", provider_input)
        self.assertFalse(
            client_instance.interactions.create.call_args.kwargs["store"]
        )
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.student,
                notification_type=Notification.Type.AI_VIDEO_RESULT,
            ).exists()
        )

    @override_settings(GEMINI_API_KEY="")
    def test_video_submission_uses_rule_based_fallback_without_api_key(self):
        self.student.current_stage = 2
        self.student.save(update_fields=["current_stage"])
        response = self.client.post(
            "/api/v1/submissions/",
            {
                "video_url_or_file": "https://video.example.test/pitch.mp4",
                "pitch_transcript": (
                    "I want to improve education in my community because "
                    "a new learning tool will help children."
                ),
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertGreaterEqual(Decimal(response.data["ai_score"]), 0)
        self.assertLessEqual(Decimal(response.data["ai_score"]), 100)
        self.assertIn("Rule-based fallback", response.data["ai_feedback"])
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.student,
                notification_type=Notification.Type.AI_VIDEO_RESULT,
            ).exists()
        )

    @override_settings(GEMINI_API_KEY="test-key")
    @patch("apps.core.services.ai_evaluation.genai.Client")
    def test_video_submission_falls_back_when_gemini_times_out(
        self,
        client_factory,
    ):
        self.student.current_stage = 2
        self.student.save(update_fields=["current_stage"])
        client = MagicMock()
        context = MagicMock()
        context.__enter__.return_value = client
        client_factory.return_value = context
        client.interactions.create.side_effect = TimeoutError(
            "Gemini request timed out"
        )

        response = self.client.post(
            "/api/v1/submissions/",
            {
                "video_url_or_file": "https://video.example.test/pitch.mp4",
                "pitch_transcript": "I want to solve a problem in my community.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertIn("Rule-based fallback", response.data["ai_feedback"])
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.student,
                notification_type=Notification.Type.AI_VIDEO_RESULT,
            ).exists()
        )

    def test_notifications_are_private_and_students_can_mark_them_read(self):
        notification = Notification.objects.create(
            recipient=self.student,
            notification_type=Notification.Type.STAGE_PASSED,
            title="Stage passed",
            message="You advanced.",
        )
        other_student = User.objects.create_user(
            username="notification-owner",
            email="notification-owner@example.test",
            password="test-password-123",
        )
        private_notification = Notification.objects.create(
            recipient=other_student,
            notification_type=Notification.Type.STAGE_PASSED,
            title="Private",
            message="This belongs to another account.",
        )

        response = self.client.get("/api/v1/notifications/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["id"] for item in response.data], [notification.pk])

        read_response = self.client.patch(
            f"/api/v1/notifications/{notification.pk}/",
            {"is_read": True},
            format="json",
        )
        self.assertEqual(read_response.status_code, 200)
        self.assertTrue(read_response.data["is_read"])

        private_response = self.client.get(
            f"/api/v1/notifications/{private_notification.pk}/"
        )
        self.assertEqual(private_response.status_code, 404)

    def test_product_approval_creates_student_notification(self):
        product = Product.objects.create(
            student=self.student,
            title="Community garden",
            template_type="poster",
        )
        admin = User.objects.create_superuser(
            username="product-admin",
            email="product-admin@example.test",
            password="test-password-123",
        )
        admin_client = APIClient()
        admin_client.force_authenticate(user=admin)

        response = admin_client.patch(
            f"/api/v1/admin/products/{product.pk}/",
            {"approval_status": Product.ApprovalStatus.APPROVED},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            Notification.objects.filter(
                recipient=self.student,
                notification_type=Notification.Type.PRODUCT_APPROVED,
            ).exists()
        )

    def test_grand_finale_requires_qualified_video_and_approved_product(self):
        admin = User.objects.create_user(
            username="finale-admin",
            email="finale-admin@example.test",
            password="test-password-123",
            role=User.Role.ADMIN,
            is_staff=True,
        )
        admin_client = APIClient()
        admin_client.force_authenticate(user=admin)
        video = VideoSubmission.objects.create(
            student=self.student,
            video_url_or_file="https://example.test/finale.mp4",
        )
        product = Product.objects.create(
            student=self.student,
            title="Finale idea",
            template_type="model",
        )

        rejected_stage_four = admin_client.patch(
            f"/api/v1/admin/users/{self.student.pk}/",
            {"current_stage": 4},
            format="json",
        )
        self.assertEqual(rejected_stage_four.status_code, 400)

        qualified_video = admin_client.patch(
            f"/api/v1/admin/videos/{video.pk}/",
            {"qualified_stage_3": True},
            format="json",
        )
        self.assertEqual(qualified_video.status_code, 200)
        self.student.refresh_from_db()
        self.assertEqual(self.student.current_stage, 3)
        self.assertFalse(self.student.qualified_for_finale)

        approved_product = admin_client.patch(
            f"/api/v1/admin/products/{product.pk}/",
            {"approval_status": Product.ApprovalStatus.APPROVED},
            format="json",
        )
        self.assertEqual(approved_product.status_code, 200)
        self.student.refresh_from_db()
        self.assertEqual(self.student.current_stage, 4)
        self.assertTrue(self.student.qualified_for_finale)
        self.assertEqual(
            Notification.objects.filter(
                recipient=self.student,
                notification_type=Notification.Type.FINALE_QUALIFIED,
            ).count(),
            1,
        )

    def test_product_order_requests_are_private_and_admin_managed(self):
        creator = User.objects.create_user(
            username="product-creator",
            email="product-creator@example.test",
            password="test-password-123",
        )
        product = Product.objects.create(
            student=creator,
            title="Community garden kit",
            template_type="model",
            approval_status=Product.ApprovalStatus.APPROVED,
        )
        requested = self.client.post(
            "/api/v1/products/orders/",
            {"product": product.pk},
            format="json",
        )
        self.assertEqual(requested.status_code, 201)
        self.assertEqual(requested.data["status"], "pending")
        self.assertEqual(
            ProductOrderRequest.objects.get().student_id,
            self.student.pk,
        )

        duplicate = self.client.post(
            "/api/v1/products/orders/",
            {"product": product.pk},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(
            len(self.client.get("/api/v1/products/orders/").data),
            1,
        )

        denied_admin_data = self.client.get("/api/v1/admin/product-orders/")
        self.assertEqual(denied_admin_data.status_code, 403)

        admin = User.objects.create_user(
            username="orders-admin",
            email="orders-admin@example.test",
            password="test-password-123",
            role=User.Role.ADMIN,
            is_staff=True,
        )
        admin_client = APIClient()
        admin_client.force_authenticate(user=admin)
        admin_list = admin_client.get("/api/v1/admin/product-orders/")
        self.assertEqual(admin_list.status_code, 200)
        self.assertEqual(len(admin_list.data), 1)
        updated = admin_client.patch(
            f"/api/v1/admin/product-orders/{requested.data['id']}/",
            {"status": ProductOrderRequest.Status.CONTACTED},
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["status"], "contacted")

    def test_admin_can_manage_prizes_while_students_cannot(self):
        denied = self.client.get("/api/v1/admin/prizes/")
        self.assertEqual(denied.status_code, 403)

        admin = User.objects.create_user(
            username="prize-admin",
            email="prize-admin@example.test",
            password="test-password-123",
            role=User.Role.ADMIN,
            is_staff=True,
        )
        admin_client = APIClient()
        admin_client.force_authenticate(user=admin)
        created = admin_client.post(
            "/api/v1/admin/prizes/",
            {
                "title": "Learning kit",
                "description": "A useful learning kit.",
                "unlocked_at_stage": 2,
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        updated = admin_client.patch(
            f"/api/v1/admin/prizes/{created.data['id']}/",
            {"title": "Updated learning kit"},
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["title"], "Updated learning kit")
        deleted = admin_client.delete(
            f"/api/v1/admin/prizes/{created.data['id']}/"
        )
        self.assertEqual(deleted.status_code, 204)

    def test_product_catalogue_is_public_and_support_is_once_per_student(self):
        approved = Product.objects.create(
            student=self.student,
            title="Community garden",
            template_type="poster",
            approval_status=Product.ApprovalStatus.APPROVED,
        )
        Product.objects.create(
            student=self.student,
            title="Pending project",
            template_type="model",
        )

        catalogue = APIClient().get("/api/v1/products/catalogue/")
        self.assertEqual(catalogue.status_code, 200)
        self.assertEqual(
            [item["title"] for item in catalogue.data],
            ["Community garden"],
        )
        self.assertNotIn("student", catalogue.data[0])

        support = self.client.post(
            f"/api/v1/products/catalogue/{approved.pk}/support/",
            {},
            format="json",
        )
        self.assertEqual(support.status_code, 200)
        self.assertEqual(support.data["support_count"], 1)
        self.assertEqual(
            ProductSupport.objects.filter(
                product=approved,
                student=self.student,
            ).count(),
            1,
        )
        refreshed_catalogue = self.client.get("/api/v1/products/catalogue/")
        self.assertTrue(refreshed_catalogue.data[0]["supported_by_me"])

        duplicate = self.client.post(
            f"/api/v1/products/catalogue/{approved.pk}/support/",
            {},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 409)
        approved.refresh_from_db()
        self.assertEqual(approved.support_count, 1)

    def test_product_creation_requires_stage_three(self):
        data = {
            "title": "Learning poster",
            "template_type": "poster",
            "description": "A poster about healthy water.",
        }
        blocked = self.client.post("/api/v1/products/", data, format="json")
        self.assertEqual(blocked.status_code, 403)

        self.student.current_stage = 3
        self.student.save(update_fields=["current_stage"])
        created = self.client.post("/api/v1/products/", data, format="json")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.data["approval_status"], "pending")

    def test_admin_winners_are_highest_passed_scores_and_include_ties(self):
        tied_student = User.objects.create_user(
            username="tied-winner",
            email="tied-winner@example.test",
            password="test-password-123",
        )
        ExamAttempt.objects.create(
            student=self.student,
            exam=self.exam,
            score=Decimal("80"),
            passed=True,
        )
        ExamAttempt.objects.create(
            student=tied_student,
            exam=self.exam,
            score=Decimal("80"),
            passed=True,
        )
        ExamAttempt.objects.create(
            student=User.objects.create_user(
                username="lower-score",
                email="lower-score@example.test",
                password="test-password-123",
            ),
            exam=self.exam,
            score=Decimal("60"),
            passed=True,
        )
        admin = User.objects.create_superuser(
            username="winner-admin",
            email="winner-admin@example.test",
            password="test-password-123",
        )
        admin_client = APIClient()
        admin_client.force_authenticate(user=admin)
        winners = admin_client.get("/api/v1/admin/winners/")

        self.assertEqual(winners.status_code, 200)
        self.assertEqual(len(winners.data), 2)
        self.assertEqual({row["score"] for row in winners.data}, {"80.00"})
        self.assertEqual(
            {row["competition_id"] for row in winners.data},
            {self.student.competition_id, tied_student.competition_id},
        )

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend"
    )
    def test_password_reset_is_non_enumerating_and_changes_password(self):
        login = APIClient().post(
            "/api/v1/accounts/login/",
            {
                "username": self.student.username,
                "password": "test-password-123",
            },
            format="json",
        )
        self.assertEqual(login.status_code, 200)

        response = APIClient().post(
            "/api/v1/accounts/password-reset/",
            {"email": self.student.email},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data,
            APIClient().post(
                "/api/v1/accounts/password-reset/",
                {"email": "missing@example.test"},
                format="json",
            ).data,
        )
        self.assertEqual(len(mail.outbox), 1)

        reset_url = next(
            line
            for line in mail.outbox[0].body.splitlines()
            if "reset-password?" in line
        )
        query = parse_qs(urlparse(reset_url).query)
        new_password = "G7!xQ4mP9#vK2s"
        confirm = APIClient().post(
            "/api/v1/accounts/password-reset/confirm/",
            {
                "uid": query["uid"][0],
                "token": query["token"][0],
                "new_password": new_password,
                "new_password_confirm": new_password,
            },
            format="json",
        )

        self.assertEqual(confirm.status_code, 200)
        self.student.refresh_from_db()
        self.assertTrue(self.student.check_password(new_password))

        stale_access_client = APIClient()
        stale_access_client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {login.data['access']}"
        )
        self.assertEqual(
            stale_access_client.get("/api/v1/accounts/profile/").status_code,
            401,
        )
        stale_refresh = APIClient().post(
            "/api/v1/accounts/token/refresh/",
            {"refresh": login.data["refresh"]},
            format="json",
        )
        self.assertEqual(stale_refresh.status_code, 401)

    def test_cors_preflight_allows_local_frontend_origins(self):
        for origin in ("http://localhost:3000", "http://localhost:5173"):
            with self.subTest(origin=origin):
                response = APIClient().options(
                    "/api/v1/accounts/login/",
                    HTTP_ORIGIN=origin,
                    HTTP_ACCESS_CONTROL_REQUEST_METHOD="POST",
                )
                self.assertEqual(
                    response["Access-Control-Allow-Origin"],
                    origin,
                )
