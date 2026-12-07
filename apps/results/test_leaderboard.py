
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.competition.models import Competition, CompetitionCategory
from apps.examinations.models import Examination, ExaminationAttempt
from apps.results.models import ExaminationResult
from apps.students.models import StudentProfile


User = get_user_model()


class AcademicChampionsLeaderboardTests(APITestCase):
    def setUp(self):
        self.competition = Competition.objects.create(
            name="BEARILLY Academic Champions Test",
            slug="bearilly-academic-champions-test",
        )

        self.category = CompetitionCategory.objects.create(
            competition=self.competition,
            level=CompetitionCategory.Level.PRIMARY_JUNIOR,
        )

        self.examination = Examination.objects.create(
            competition_category=self.category,
            title="Academic Champions Examination",
        )

        self.url = "/api/v1/results/leaderboard/"

    def create_result(
        self,
        number,
        percentage,
        approved=True,
        qualification_status=ExaminationResult.QualificationStatus.PASSED,
    ):
        user = User.objects.create_user(
            username=f"champion_student_{number}",
            email=f"champion{number}@example.com",
            password="TestPassword123!",
            role="STUDENT",
            first_name=f"Champion{number}",
            last_name="Student",
        )

        student = StudentProfile.objects.create(
            user=user,
            registration_number=f"BRL-CHAMP-{number:04d}",
            school_name="BEARILLY Test School",
            class_level="Primary 4",
            competition_category=StudentProfile.CompetitionCategory.PRIMARY_JUNIOR,
            is_approved=approved,
        )

        attempt = ExaminationAttempt.objects.create(
            examination=self.examination,
            student=student,
            deadline_at=timezone.now() + timedelta(hours=1),
        )

        return ExaminationResult.objects.create(
            attempt=attempt,
            student=student,
            competition=self.competition,
            category=self.category,
            total_questions=40,
            total_marks=Decimal("100.00"),
            marks_obtained=Decimal(str(percentage)),
            percentage=Decimal(str(percentage)),
            qualification_status=qualification_status,
            graded_at=timezone.now(),
        )

    def test_leaderboard_is_public(self):
        self.create_result(1, "95.00")

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_leaderboard_ranks_highest_scores_first(self):
        self.create_result(1, "75.00")
        self.create_result(2, "95.00")
        self.create_result(3, "85.00")
        self.create_result(4, "65.00")

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [row["percentage"] for row in response.data],
            [
                Decimal("95.00"),
                Decimal("85.00"),
                Decimal("75.00"),
            ],
        )

    def test_top_three_receive_medals(self):
        self.create_result(1, "95.00")
        self.create_result(2, "85.00")
        self.create_result(3, "75.00")

        response = self.client.get(self.url)

        self.assertEqual(
            [row["medal"] for row in response.data],
            ["GOLD", "SILVER", "BRONZE"],
        )

    def test_tied_students_share_rank_and_medal(self):
        self.create_result(1, "95.00")
        self.create_result(2, "95.00")
        self.create_result(3, "85.00")

        response = self.client.get(self.url)

        self.assertEqual(
            [row["rank"] for row in response.data],
            [1, 1, 3],
        )

        self.assertEqual(
            [row["medal"] for row in response.data],
            ["GOLD", "GOLD", "BRONZE"],
        )

    def test_unapproved_students_are_excluded(self):
        self.create_result(1, "99.00", approved=False)
        self.create_result(2, "85.00")

        response = self.client.get(self.url)

        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["percentage"], Decimal("85.00"))

    def test_failed_students_are_excluded(self):
        self.create_result(
            1,
            "99.00",
            qualification_status=ExaminationResult.QualificationStatus.FAILED,
        )
        self.create_result(2, "85.00")

        response = self.client.get(self.url)

        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["percentage"], Decimal("85.00"))

    def test_public_response_does_not_expose_private_student_details(self):
        self.create_result(1, "95.00")

        response = self.client.get(self.url)

        row = response.data[0]

        self.assertIn("student_name", row)
        self.assertNotIn("registration_number", row)
        self.assertNotIn("email", row)
        self.assertNotIn("school_name", row)
