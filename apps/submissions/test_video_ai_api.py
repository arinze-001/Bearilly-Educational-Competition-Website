
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.submissions.video_ai import VideoAIAssessmentError


User = get_user_model()


class AdminRunAIVideoAssessmentAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            username="video_ai_admin",
            email="video_ai_admin@example.com",
            password="StrongPass123!",
            role="ADMIN",
            is_staff=True,
        )

        self.student = User.objects.create_user(
            username="video_ai_student",
            email="video_ai_student@example.com",
            password="StrongPass123!",
            role="STUDENT",
        )

        self.url = (
            "/api/v1/submissions/admin/submissions/999/run-ai/"
        )

    def test_unauthenticated_user_cannot_run_ai_assessment(self):
        response = self.client.post(self.url)

        self.assertIn(response.status_code, [401, 403])

    @patch("apps.submissions.api.views.run_video_ai_assessment")
    def test_student_cannot_run_ai_assessment(self, mock_assessment):
        self.client.force_authenticate(user=self.student)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 403)
        mock_assessment.assert_not_called()

    @patch("apps.submissions.api.views.run_video_ai_assessment")
    def test_administrator_can_run_ai_assessment(
        self,
        mock_assessment,
    ):
        expected_result = {
            "submission_id": 999,
            "assessment_id": 1,
            "decision": "NEEDS_HUMAN_REVIEW",
            "score": "85.50",
            "provider": "OpenAI",
            "model_version": "gpt-4.1-mini",
            "status": "UNDER_REVIEW",
            "human_review_required": True,
        }

        mock_assessment.return_value = expected_result

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, expected_result)

        mock_assessment.assert_called_once_with(
            submission_id=999,
        )

    def test_missing_submission_returns_safe_error(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data["detail"],
            "Video submission does not exist.",
        )

    @patch("apps.submissions.api.views.run_video_ai_assessment")
    def test_assessment_failure_returns_controlled_error(
        self,
        mock_assessment,
    ):
        mock_assessment.side_effect = VideoAIAssessmentError(
            "Unable to extract representative video frames."
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data["detail"],
            "Unable to extract representative video frames.",
        )
