from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.students.models import StudentProfile
from apps.competition.models import Competition, CompetitionCategory
from apps.examinations.models import Examination, ExaminationAttempt
from apps.results.models import ExaminationResult
from apps.prizes.models import PrizeCategory, Prize, PrizeRedemption
from apps.prizes.services import (
    request_prize,
    review_prize_redemption,
    fulfill_prize_redemption,
    cancel_prize_redemption,
)


class PrizeInventoryServiceTests(TestCase):

    def setUp(self):
        self.student_user = User.objects.create_user(
            username="inventory_student",
            email="inventory_student@example.com",
            password="TestPass123!",
            role="STUDENT",
        )

        self.admin_user = User.objects.create_user(
            username="inventory_admin",
            email="inventory_admin@example.com",
            password="TestPass123!",
            role="ADMIN",
        )

        self.student = StudentProfile.objects.create(
            user=self.student_user,
            registration_number="BRL-INVENTORY001",
            school_name="Inventory Test School",
            class_level="Primary 5",
            competition_category="PRIMARY_SENIOR",
        )

        self.competition = Competition.objects.create(
            name="Inventory Test Competition",
            slug="inventory-test-competition",
            status=Competition.Status.ACTIVE,
            is_published=True,
        )

        self.competition_category = CompetitionCategory.objects.create(
            competition=self.competition,
            level=CompetitionCategory.Level.PRIMARY_SENIOR,
            minimum_questions=1,
            examination_duration_minutes=60,
            pass_mark_percentage=Decimal("50.00"),
        )

        self.examination = Examination.objects.create(
            competition_category=self.competition_category,
            title="Inventory Test Examination",
            total_questions=1,
            duration_minutes=60,
            is_published=True,
        )

        self.attempt = ExaminationAttempt.objects.create(
            examination=self.examination,
            student=self.student,
            attempt_number=1,
            status=ExaminationAttempt.Status.GRADED,
            deadline_at=timezone.now() + timedelta(hours=1),
            total_marks=100,
            marks_obtained=Decimal("80.00"),
            percentage=Decimal("80.00"),
            is_passed=True,
        )

        self.result = ExaminationResult.objects.create(
            attempt=self.attempt,
            student=self.student,
            competition=self.competition,
            category=self.competition_category,
            total_questions=1,
            correct_answers=1,
            incorrect_answers=0,
            unanswered_questions=0,
            total_marks=Decimal("100.00"),
            marks_obtained=Decimal("80.00"),
            percentage=Decimal("80.00"),
            qualification_status=(
                ExaminationResult.QualificationStatus.PASSED
            ),
        )

        self.prize_category = PrizeCategory.objects.create(
            name="Inventory Test Rewards",
            description="Rewards for inventory tests",
            is_active=True,
        )

        self.prize = Prize.objects.create(
            category=self.prize_category,
            name="Inventory Test School Bag",
            description="Prize used for inventory tests",
            quantity_available=10,
            availability=Prize.Availability.AVAILABLE,
            minimum_percentage=Decimal("50.00"),
            is_published=True,
        )

    def refresh_prize(self):
        self.prize.refresh_from_db()
        return self.prize

    def create_redemption(self):
        return request_prize(
            student_user=self.student_user,
            prize_id=self.prize.pk,
            examination_result_id=self.result.pk,
        )

    def test_request_reserves_and_persists_inventory(self):
        redemption = self.create_redemption()

        self.assertEqual(
            redemption.status,
            PrizeRedemption.Status.PENDING,
        )

        self.assertEqual(
            self.refresh_prize().quantity_available,
            9,
        )

    def test_rejection_restores_and_persists_inventory(self):
        redemption = self.create_redemption()

        review_prize_redemption(
            redemption_id=redemption.pk,
            reviewer=self.admin_user,
            decision=PrizeRedemption.Status.REJECTED,
            admin_notes="Test rejection",
        )

        self.assertEqual(
            self.refresh_prize().quantity_available,
            10,
        )

    def test_approval_keeps_inventory_reserved(self):
        redemption = self.create_redemption()

        review_prize_redemption(
            redemption_id=redemption.pk,
            reviewer=self.admin_user,
            decision=PrizeRedemption.Status.APPROVED,
        )

        self.assertEqual(
            self.refresh_prize().quantity_available,
            9,
        )

    def test_fulfilment_does_not_restore_inventory(self):
        redemption = self.create_redemption()

        review_prize_redemption(
            redemption_id=redemption.pk,
            reviewer=self.admin_user,
            decision=PrizeRedemption.Status.APPROVED,
        )

        fulfill_prize_redemption(
            redemption_id=redemption.pk,
            reviewer=self.admin_user,
        )

        self.assertEqual(
            self.refresh_prize().quantity_available,
            9,
        )

    def test_cancellation_restores_and_persists_inventory(self):
        redemption = self.create_redemption()

        cancel_prize_redemption(
            redemption_id=redemption.pk,
            student_user=self.student_user,
        )

        self.assertEqual(
            self.refresh_prize().quantity_available,
            10,
        )

    def test_request_updates_availability_when_last_unit_is_reserved(self):
        self.prize.quantity_available = 1
        self.prize.save()

        self.create_redemption()

        self.refresh_prize()

        self.assertEqual(
            self.prize.quantity_available,
            0,
        )

        self.assertEqual(
            self.prize.availability,
            Prize.Availability.OUT_OF_STOCK,
        )