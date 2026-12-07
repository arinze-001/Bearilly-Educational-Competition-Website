
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from apps.students.models import StudentProfile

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
            is_staff=True,
        )

        self.non_staff_admin = User.objects.create_user(
            username="non_staff_admin",
            email="non_staff_admin@example.com",
            password="TestPassword123!",
            role="ADMIN",
            is_staff=False,
        )

        self.staff_user = User.objects.create_user(
            username="result_staff",
            email="result_staff@example.com",
            password="TestPassword123!",
            role="STAFF",
            is_staff=True,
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

    def test_student_can_access_results_endpoint(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.get(self.results_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_with_staff_status_can_access_results(self):
        self.client.force_authenticate(user=self.admin_user)

        response = self.client.get(self.results_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_without_staff_status_cannot_access_results(self):
        self.client.force_authenticate(user=self.non_staff_admin)

        response = self.client.get(self.results_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_staff_without_admin_role_cannot_access_results(self):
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
            is_staff=True,
        )

        self.non_staff_admin = User.objects.create_user(
            username="audit_non_staff_admin",
            email="audit_non_staff_admin@example.com",
            password="TestPassword123!",
            role="ADMIN",
            is_staff=False,
        )

        self.staff_user = User.objects.create_user(
            username="audit_staff",
            email="audit_staff@example.com",
            password="TestPassword123!",
            role="STAFF",
            is_staff=True,
        )

        self.audit_url = "/api/v1/results/1/audit/"

    def test_student_cannot_access_result_audit_logs(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.get(self.audit_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_staff_without_admin_role_cannot_access_audit_logs(self):
        self.client.force_authenticate(user=self.staff_user)

        response = self.client.get(self.audit_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_without_staff_status_cannot_access_audit_logs(self):
        self.client.force_authenticate(user=self.non_staff_admin)

        response = self.client.get(self.audit_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_with_staff_status_can_access_audit_logs(self):
        self.client.force_authenticate(user=self.admin_user)

        response = self.client.get(self.audit_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )
