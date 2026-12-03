
from datetime import date

from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.test import APITestCase

from apps.students.models import StudentProfile, GuardianProfile


User = get_user_model()


class StudentProfileAPITests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="student_test",
            email="student_test@example.com",
            password="TestPassword123!",
        )

        self.client.force_authenticate(user=self.user)

        self.create_url = "/api/v1/students/profile/create/"
        self.profile_url = "/api/v1/students/profile/"

        self.profile_data = {
            "date_of_birth": "2014-05-15",
            "school_name": "Test School",
            "school_address": "Test Address",
            "class_level": "Primary 5",
            "competition_category": "PRIMARY_SENIOR",
            "state": "Lagos",
            "country": "Nigeria",
        }

    def test_student_can_create_profile(self):
        response = self.client.post(
            self.create_url,
            self.profile_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        profile = StudentProfile.objects.get(user=self.user)

        self.assertTrue(
            profile.registration_number.startswith("BRL-")
        )

    def test_student_cannot_create_duplicate_profile(self):
        self.client.post(
            self.create_url,
            self.profile_data,
            format="json",
        )

        response = self.client.post(
            self.create_url,
            self.profile_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    def test_student_can_view_own_profile(self):
        self.client.post(
            self.create_url,
            self.profile_data,
            format="json",
        )

        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["school_name"],
            "Test School",
        )

    def test_student_cannot_view_profile_without_creating_one(self):
        response = self.client.get(self.profile_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_student_cannot_modify_approval_status(self):
        self.client.post(
            self.create_url,
            self.profile_data,
            format="json",
        )

        self.client.patch(
            self.profile_url,
            {"is_approved": True},
            format="json",
        )

        profile = StudentProfile.objects.get(user=self.user)

        self.assertFalse(profile.is_approved)


class GuardianAPITests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="guardian_student",
            email="guardian_student@example.com",
            password="TestPassword123!",
        )

        self.client.force_authenticate(user=self.user)

        self.student = StudentProfile.objects.create(
            user=self.user,
            registration_number="BRL-GUARDIAN01",
            date_of_birth=date(2010, 5, 15),
            school_name="Test Secondary School",
            school_address="Test Address",
            class_level="SS1",
            competition_category="SENIOR_SECONDARY",
            state="Lagos",
            country="Nigeria",
        )

        self.guardian_url = "/api/v1/students/guardians/"

        self.guardian_data = {
            "full_name": "Test Guardian",
            "relationship": "FATHER",
            "phone_number": "+2348000000000",
            "email": "guardian@example.com",
            "address": "Test Guardian Address",
            "is_primary_contact": True,
        }

    def test_student_can_add_guardian(self):
        response = self.client.post(
            self.guardian_url,
            self.guardian_data,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertTrue(
            GuardianProfile.objects.filter(
                student=self.student
            ).exists()
        )

    def test_student_can_list_own_guardians(self):
        GuardianProfile.objects.create(
            student=self.student,
            **self.guardian_data,
        )

        response = self.client.get(self.guardian_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        results = (
            response.data["results"]
            if isinstance(response.data, dict)
            else response.data
        )

        self.assertEqual(len(results), 1)

    def test_unauthenticated_user_cannot_access_student_api(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.guardian_url)

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )
