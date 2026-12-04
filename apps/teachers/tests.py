
import re

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.teachers.models import TeacherProfile


User = get_user_model()


class TeacherManagementAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.admin = User.objects.create_user(
            username="bearilly_admin",
            email="admin@bearilly.test",
            password="AdminSecure!2026",
            role="ADMIN",
        )

        self.student = User.objects.create_user(
            username="bearilly_student",
            email="student@bearilly.test",
            password="StudentSecure!2026",
            role="STUDENT",
        )

        self.teacher_user = User.objects.create_user(
            username="bearilly_teacher",
            email="teacher@bearilly.test",
            password="TeacherSecure!2026",
            role="TEACHER",
        )

        self.teacher = TeacherProfile.objects.create(
            user=self.teacher_user,
            employee_number="TCH-TEST000001",
            qualification="B.Ed",
            specialization="Mathematics",
            school_name="Bearilly International School",
        )

        self.teacher_url = "/api/v1/teachers/"
        self.my_profile_url = "/api/v1/teachers/my-profile/"

    def test_admin_can_list_teachers(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(self.teacher_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(
            response.data[0]["employee_number"],
            "TCH-TEST000001",
        )

    def test_admin_can_create_teacher_account(self):
        self.client.force_authenticate(user=self.admin)

        payload = {
            "username": "new_bearilly_teacher",
            "password": "B3arilly!Teacher#2026",
            "first_name": "John",
            "last_name": "Teacher",
            "email": "john.teacher@bearilly.test",
            "phone_number": "+971500000001",
            "qualification": "M.Ed",
            "specialization": "Science",
            "school_name": "Bearilly International School",
        }

        response = self.client.post(
            self.teacher_url,
            payload,
            format="json",
        )

        self.assertEqual(
            response.status_code,
            201,
            response.data,
        )

        created_user = User.objects.get(
            username="new_bearilly_teacher"
        )

        self.assertEqual(created_user.role, "TEACHER")
        self.assertTrue(created_user.check_password(payload["password"]))

        profile = TeacherProfile.objects.get(user=created_user)

        self.assertTrue(
            re.fullmatch(
                r"TCH-[A-F0-9]{10}",
                profile.employee_number,
            )
        )

        self.assertEqual(profile.qualification, "M.Ed")
        self.assertEqual(
            profile.specialization,
            "Science",
        )

    def test_teacher_cannot_list_all_teachers(self):
        self.client.force_authenticate(user=self.teacher_user)

        response = self.client.get(self.teacher_url)

        self.assertEqual(response.status_code, 403)

    def test_teacher_cannot_create_another_teacher(self):
        self.client.force_authenticate(user=self.teacher_user)

        payload = {
            "username": "unauthorized_teacher",
            "password": "B3arilly!Teacher#2026",
            "first_name": "Unauthorized",
            "last_name": "User",
            "email": "unauthorized@bearilly.test",
        }

        response = self.client.post(
            self.teacher_url,
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        self.assertFalse(
            User.objects.filter(
                username="unauthorized_teacher"
            ).exists()
        )

    def test_student_cannot_access_teacher_management(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.teacher_url)

        self.assertEqual(response.status_code, 403)

    def test_teacher_can_view_own_profile(self):
        self.client.force_authenticate(user=self.teacher_user)

        response = self.client.get(self.my_profile_url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["employee_number"],
            self.teacher.employee_number,
        )
        self.assertEqual(
            response.data["user"]["role"],
            "TEACHER",
        )

    def test_teacher_can_update_own_profile(self):
        self.client.force_authenticate(user=self.teacher_user)

        response = self.client.patch(
            self.my_profile_url,
            {
                "qualification": "Master of Education",
                "specialization": "Physics",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.teacher.refresh_from_db()

        self.assertEqual(
            self.teacher.qualification,
            "Master of Education",
        )
        self.assertEqual(
            self.teacher.specialization,
            "Physics",
        )

    def test_student_cannot_access_teacher_profile(self):
        self.client.force_authenticate(user=self.student)

        response = self.client.get(self.my_profile_url)

        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_user_cannot_access_teachers(self):
        response = self.client.get(self.teacher_url)

        self.assertEqual(response.status_code, 401)
