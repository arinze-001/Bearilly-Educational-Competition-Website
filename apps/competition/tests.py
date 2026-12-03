
from datetime import datetime

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.competition.models import (
    Competition,
    CompetitionCategory,
)


class CompetitionAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.competition = Competition.objects.create(
            name="BEARILLY 2026",
            slug="bearilly-2026",
            description="BEARILLY competition test.",
            start_date=timezone.make_aware(
                datetime(2026, 12, 10)
            ),
            end_date=timezone.make_aware(
                datetime(2026, 12, 20)
            ),
            registration_start=timezone.make_aware(
                datetime(2026, 12, 1)
            ),
            registration_end=timezone.make_aware(
                datetime(2026, 12, 9)
            ),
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

    def test_public_competition_list(self):
        response = self.client.get(
            "/api/v1/competitions/"
        )

        self.assertEqual(response.status_code, 200)

    def test_public_competition_detail(self):
        response = self.client.get(
            f"/api/v1/competitions/{self.competition.slug}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["name"],
            self.competition.name,
        )

    def test_public_category_list(self):
        response = self.client.get(
            "/api/v1/competitions/categories/"
        )

        self.assertEqual(response.status_code, 200)

    def test_registration_requires_authentication(self):
        response = self.client.get(
            "/api/v1/competitions/registrations/"
        )

        self.assertEqual(response.status_code, 401)

    def test_registration_detail_requires_authentication(self):
        response = self.client.get(
            "/api/v1/competitions/registrations/1/"
        )

        self.assertEqual(response.status_code, 401)
