
from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.competition.models import Competition, CompetitionCategory
from apps.examinations.models import Examination


class ExaminationAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.user = User.objects.create_user(
            username="examination_student",
            email="student@example.com",
            password="TestPassword123!",
        )

        now = timezone.now()

        self.competition = Competition.objects.create(
            name="BEARILLY Examination Test",
            slug="bearilly-examination-test",
            description="Examination API test.",
            start_date=now + timedelta(days=10),
            end_date=now + timedelta(days=20),
            registration_start=now - timedelta(days=2),
            registration_end=now + timedelta(days=5),
            status=Competition.Status.REGISTRATION_OPEN,
            is_published=True,
        )

        self.category = CompetitionCategory.objects.create(
            competition=self.competition,
            level=CompetitionCategory.Level.PRIMARY_JUNIOR,
            minimum_questions=40,
            examination_duration_minutes=60,
            pass_mark_percentage=50,
            is_active=True,
        )

        self.examination = Examination.objects.create(
            competition_category=self.category,
            title="BEARILLY Mathematics Examination",
            description="Mathematics examination test.",
            total_questions=40,
            duration_minutes=60,
            randomize_questions=True,
            randomize_options=True,
            is_published=True,
            answer_release_delay_hours=24,
        )

    def test_available_examinations_require_authentication(self):
        response = self.client.get(
            "/api/v1/examinations/"
        )

        self.assertEqual(response.status_code, 401)

    def test_start_examination_requires_authentication(self):
        response = self.client.post(
            f"/api/v1/examinations/{self.examination.id}/start/"
        )

        self.assertEqual(response.status_code, 401)

    def test_attempt_detail_requires_authentication(self):
        response = self.client.get(
            "/api/v1/examinations/attempts/1/"
        )

        self.assertEqual(response.status_code, 401)

    def test_save_answer_requires_authentication(self):
        response = self.client.post(
            "/api/v1/examinations/answers/save/",
            {},
            format="json",
        )

        self.assertEqual(response.status_code, 401)

    def test_submit_examination_requires_authentication(self):
        response = self.client.post(
            "/api/v1/examinations/attempts/1/submit/"
        )

        self.assertEqual(response.status_code, 401)

    def test_authenticated_student_can_list_examinations(self):
        self.client.force_authenticate(user=self.user)

        response = self.client.get(
            "/api/v1/examinations/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["title"],
            self.examination.title,
        )
