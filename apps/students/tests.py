
from datetime import date

from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.test import APITestCase

from apps.students.models import (
    StudentProfile,
    GuardianProfile,
    GuardianStudentLink,
)


User = get_user_model()


def create_student_profile(user, registration_number):
    return StudentProfile.objects.create(
        user=user,
        registration_number=registration_number,
        date_of_birth=date(2010, 5, 15),
        school_name="Test Secondary School",
        school_address="Test Address",
        class_level="SS1",
        competition_category="SENIOR_SECONDARY",
        state="Lagos",
        country="Nigeria",
    )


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

        self.student = create_student_profile(
            self.user,
            "BRL-GUARDIAN01",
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


class GuardianPortalAPITests(APITestCase):

    def setUp(self):
        self.admin = User.objects.create_user(
            username="guardian_admin",
            email="guardian_admin@example.com",
            password="AdminPassword123!",
            role=User.Role.ADMIN,
        )

        self.guardian = User.objects.create_user(
            username="parent_account",
            email="parent_login@example.com",
            password="GuardianPassword123!",
            role=User.Role.GUARDIAN,
        )

        self.other_guardian = User.objects.create_user(
            username="other_parent",
            email="other_parent@example.com",
            password="GuardianPassword123!",
            role=User.Role.GUARDIAN,
        )

        self.student_user = User.objects.create_user(
            username="linked_student",
            email="linked_student@example.com",
            password="StudentPassword123!",
            role=User.Role.STUDENT,
        )

        self.other_student_user = User.objects.create_user(
            username="unlinked_student",
            email="unlinked_student@example.com",
            password="StudentPassword123!",
            role=User.Role.STUDENT,
        )

        self.student = create_student_profile(
            self.student_user,
            "BRL-LINKED001",
        )

        self.other_student = create_student_profile(
            self.other_student_user,
            "BRL-UNLINKED01",
        )

        self.contact = GuardianProfile.objects.create(
            student=self.student,
            full_name="Parent Contact",
            relationship="FATHER",
            phone_number="+2348000000001",
            email="older_contact_email@example.com",
            address="Parent Address",
            is_primary_contact=True,
        )

        self.link = GuardianStudentLink.objects.create(
            guardian=self.guardian,
            student=self.student,
            guardian_contact=self.contact,
            linked_by=self.admin,
        )

        self.portal_url = (
            "/api/v1/students/guardian-portal/students/"
        )

        self.admin_links_url = (
            "/api/v1/students/admin/guardian-links/"
        )

    def get_results(self, response):
        if isinstance(response.data, dict):
            return response.data.get("results", [])
        return response.data

    def test_guardian_can_list_own_linked_students(self):
        self.client.force_authenticate(user=self.guardian)

        response = self.client.get(self.portal_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        results = self.get_results(response)

        self.assertEqual(len(results), 1)

        self.assertEqual(
            results[0]["registration_number"],
            "BRL-LINKED001",
        )

    def test_guardian_cannot_view_unlinked_student(self):
        self.client.force_authenticate(user=self.guardian)

        response = self.client.get(
            f"{self.portal_url}{self.other_student.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_guardian_can_view_linked_student_details(self):
        self.client.force_authenticate(user=self.guardian)

        response = self.client.get(
            f"{self.portal_url}{self.student.id}/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            response.data["registration_number"],
            "BRL-LINKED001",
        )

    def test_guardian_cannot_view_inactive_link(self):
        self.link.is_active = False
        self.link.save(update_fields=["is_active"])

        self.client.force_authenticate(user=self.guardian)

        response = self.client.get(self.portal_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.assertEqual(
            self.get_results(response),
            [],
        )

    def test_student_cannot_access_guardian_portal(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.get(self.portal_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_unauthenticated_user_cannot_access_guardian_portal(self):
        self.client.force_authenticate(user=None)

        response = self.client.get(self.portal_url)

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )

    def test_admin_can_create_guardian_student_link(self):
        another_contact = GuardianProfile.objects.create(
            student=self.student,
            full_name="Second Parent Contact",
            relationship="MOTHER",
            phone_number="+2348000000002",
            email="different_contact@example.com",
            address="Second Parent Address",
            is_primary_contact=False,
        )

        # A guardian must not manage guardian-student relationships.
        self.client.force_authenticate(user=self.other_guardian)

        response = self.client.post(
            self.admin_links_url,
            {},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

        # An administrator can create the relationship.
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.admin_links_url,
            {
                "guardian": self.other_guardian.id,
                "student": self.student.id,
                "guardian_contact": another_contact.id,
                "is_active": True,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
            response.data,
        )

        created_link = GuardianStudentLink.objects.get(
            guardian=self.other_guardian,
            student=self.student,
        )

        self.assertEqual(
            created_link.linked_by,
            self.admin,
        )

    def test_admin_can_deactivate_guardian_link(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            f"{self.admin_links_url}{self.link.id}/",
            {"is_active": False},
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        self.link.refresh_from_db()

        self.assertFalse(self.link.is_active)

    def test_student_cannot_manage_guardian_links(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.get(self.admin_links_url)

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_admin_cannot_link_contact_from_another_student(self):
        other_contact = GuardianProfile.objects.create(
            student=self.other_student,
            full_name="Different Student Parent",
            relationship="MOTHER",
            phone_number="+2348000000003",
            email="different_student_parent@example.com",
            address="Different Address",
        )

        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.admin_links_url,
            {
                "guardian": self.other_guardian.id,
                "student": self.student.id,
                "guardian_contact": other_contact.id,
                "is_active": True,
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )
