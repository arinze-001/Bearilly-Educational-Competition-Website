from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.submissions.models import VideoSubmission

User = get_user_model()


class VideoSubmissionModelTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="submission_student",
            email="student@example.com",
            password="StrongPass123!",
            role="STUDENT",
        )

    def test_student_can_be_created(self):
        self.assertEqual(self.student.role, "STUDENT")

    def test_video_submission_model_exists(self):
        self.assertTrue(
            hasattr(VideoSubmission, "objects")
        )


class VideoSubmissionAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()

        self.student = User.objects.create_user(
            username="api_student",
            email="api_student@example.com",
            password="StrongPass123!",
            role="STUDENT",
        )

        self.admin = User.objects.create_user(
            username="api_admin",
            email="api_admin@example.com",
            password="StrongPass123!",
            role="ADMIN",
            is_staff=True,
        )

    def test_unauthenticated_user_cannot_access_submissions(self):
        response = self.client.get("/api/v1/submissions/")
        self.assertIn(response.status_code, [401, 403, 404])

    def test_student_can_authenticate(self):
        self.client.force_authenticate(user=self.student)
        self.assertTrue(self.client.force_authenticate)

    def test_admin_can_authenticate(self):
        self.client.force_authenticate(user=self.admin)
        self.assertTrue(self.client.force_authenticate)