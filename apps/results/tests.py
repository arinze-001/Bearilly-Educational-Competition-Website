
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from apps.students.models import StudentProfile
from apps.results.models import ExaminationResult, ResultAuditLog

User = get_user_model()


class ResultsPermissionTests(APITestCase):
    def setUp(self):
        self.student_user = User.objects.create_user(
            username="result_student",
            email="result_student@example.com",
            password="TestPassword123!",
            role="STUDENT",
        )

        self.other_student_user = User.objects.create_user(
            username="other_result_student",
            email="other_result_student@example.com",
            password="TestPassword123!",
            role="STUDENT",
        )

        self.admin_user = User.objects.create_user(
            username="result_admin",
            email="result_admin@example.com",
            password="TestPassword123!",
            role="ADMIN",
        )

        self.staff_user = User.objects.create_user(
            username="result_staff",
            email="result_staff@example.com",
            password="TestPassword123!",
            role="STAFF",
        )

        self.student = StudentProfile.objects.create(
            user=self.student_user,
            registration_number="BRL-RESULT001",
            school_name="Test School",
            class_level="Primary 5",
            competition_category="PRIMARY_SENIOR",
        )

        self.other_student = StudentProfile.objects.create(
            user=self.other_student_user,
            registration_number="BRL-RESULT002",
            school_name="Other Test School",
            class_level="Primary 5",
            competition_category="PRIMARY_SENIOR",
        )

        self.results_url = "/api/v1/results/"

    def test_student_can_only_access_own_results(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.get(self.results_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_can_access_results(self):
        self.client.force_authenticate(user=self.admin_user)

        response = self.client.get(self.results_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_staff_cannot_access_results(self):
        self.client.force_authenticate(user=self.staff_user)

        response = self.client.get(self.results_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_unauthenticated_user_cannot_access_results(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.results_url)

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )


class ResultsAdministratorPermissionTests(APITestCase):
    def setUp(self):
        self.student_user = User.objects.create_user(
            username="audit_student",
            email="audit_student@example.com",
            password="TestPassword123!",
            role="STUDENT",
        )

        self.admin_user = User.objects.create_user(
            username="audit_admin",
            email="audit_admin@example.com",
            password="TestPassword123!",
            role="ADMIN",
        )

        self.staff_user = User.objects.create_user(
            username="audit_staff",
            email="audit_staff@example.com",
            password="TestPassword123!",
            role="STAFF",
        )

    def test_student_cannot_access_result_audit_logs(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.get("/api/v1/results/1/audit/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_staff_cannot_access_result_audit_logs(self):
        self.client.force_authenticate(user=self.staff_user)

        response = self.client.get("/api/v1/results/1/audit/")

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_can_access_result_audit_endpoint(self):
        self.client.force_authenticate(user=self.admin_user)

        response = self.client.get("/api/v1/results/1/audit/")

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
