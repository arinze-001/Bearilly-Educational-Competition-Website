
from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.students.models import StudentProfile
from apps.results.models import ExaminationResult
from apps.prizes.models import (
    PrizeCategory,
    Prize,
    PrizeRedemption,
)


class PrizeAPITests(APITestCase):

    def setUp(self):
        self.student = User.objects.create_user(
            username="prize_student",
            email="student@example.com",
            password="TestPass123!",
            role="STUDENT",
        )

        self.other_student = User.objects.create_user(
            username="other_student",
            email="other@example.com",
            password="TestPass123!",
            role="STUDENT",
        )

        self.admin = User.objects.create_user(
            username="prize_admin",
            email="admin@example.com",
            password="TestPass123!",
            role="ADMIN",
        )

        self.staff = User.objects.create_user(
            username="prize_staff",
            email="staff@example.com",
            password="TestPass123!",
            role="STAFF",
            is_staff=True,
        )

        self.student_profile = StudentProfile.objects.create(
            user=self.student,
            registration_number="BRL-PRIZE0001",
            school_name="Test School",
            class_level="Primary 5",
            competition_category="PRIMARY_SENIOR",
        )

        self.other_student_profile = StudentProfile.objects.create(
            user=self.other_student,
            registration_number="BRL-PRIZE0002",
            school_name="Other School",
            class_level="Primary 5",
            competition_category="PRIMARY_SENIOR",
        )

        self.category = PrizeCategory.objects.create(
            name="School Supplies",
            description="Educational rewards",
            is_active=True,
        )

        self.prize = Prize.objects.create(
            category=self.category,
            name="School Bag",
            description="Competition reward",
            quantity_available=10,
            availability=Prize.Availability.AVAILABLE,
            minimum_percentage=Decimal("50.00"),
            is_published=True,
        )

    def test_student_can_list_available_prizes(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get("/api/v1/prizes/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_unauthenticated_user_cannot_list_prizes(self):
        response = self.client.get("/api/v1/prizes/")

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    def test_student_can_list_prize_categories(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            "/api/v1/prizes/categories/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_only_students_can_access_eligible_prizes(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            "/api/v1/prizes/eligible/",
            {"examination_result_id": 1},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_eligible_endpoint_requires_result_id(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            "/api/v1/prizes/eligible/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_student_can_list_own_redemptions(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            "/api/v1/prizes/redemptions/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_cannot_use_student_redemption_endpoint(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            "/api/v1/prizes/redemptions/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_student_cannot_access_admin_redemptions(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            "/api/v1/prizes/admin/redemptions/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_can_access_admin_redemptions(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            "/api/v1/prizes/admin/redemptions/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_staff_can_access_admin_redemptions(self):
        self.client.force_authenticate(user=self.staff)

        response = self.client.get(
            "/api/v1/prizes/admin/redemptions/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_filter_redemptions_by_status(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            "/api/v1/prizes/admin/redemptions/",
            {"status": PrizeRedemption.Status.PENDING},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_cannot_use_invalid_redemption_status(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            "/api/v1/prizes/admin/redemptions/",
            {"status": "INVALID"},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_inactive_category_is_not_listed(self):
        self.category.is_active = False
        self.category.save()

        self.client.force_authenticate(user=self.student)

        response = self.client.get(
            "/api/v1/prizes/categories/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_unpublished_prize_is_not_available(self):
        self.prize.is_published = False
        self.prize.save()

        self.client.force_authenticate(user=self.student)

        response = self.client.get("/api/v1/prizes/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_out_of_stock_prize_is_not_available(self):
        self.prize.quantity_available = 0
        self.prize.availability = Prize.Availability.OUT_OF_STOCK
        self.prize.save()

        self.client.force_authenticate(user=self.student)

        response = self.client.get("/api/v1/prizes/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)
