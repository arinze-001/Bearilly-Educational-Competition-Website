from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from apps.accounts.models import User
from apps.accounts.serializers import (
    AccountRegistrationSerializer,
    UserSerializer,
)
from apps.accounts.views import (
    AccountRegistrationView,
    CurrentUserView,
    AccountProfileView,
)
from apps.accounts.permissions import (
    IsAccountOwner,
    IsAccountAdministrator,
)


class AccountRegistrationSerializerTests(TestCase):

    def setUp(self):
        self.valid_data = {
            "username": "student001",
            "first_name": "Test",
            "last_name": "Student",
            "email": "student@example.com",
            "phone_number": "08012345678",
            "password": "SecurePass123!",
            "password_confirm": "SecurePass123!",
        }

    def test_student_registration(self):
        serializer = AccountRegistrationSerializer(data=self.valid_data)

        self.assertTrue(serializer.is_valid(), serializer.errors)

        user = serializer.save()

        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertTrue(user.check_password("SecurePass123!"))
        self.assertFalse(user.is_email_verified)

    def test_password_mismatch_is_rejected(self):
        data = self.valid_data.copy()
        data["password_confirm"] = "DifferentPass123!"

        serializer = AccountRegistrationSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("password_confirm", serializer.errors)

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(
            username="existing",
            email="student@example.com",
            password="ExistingPass123!",
        )

        serializer = AccountRegistrationSerializer(data=self.valid_data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)

    def test_short_password_is_rejected(self):
        data = self.valid_data.copy()
        data["password"] = "short"
        data["password_confirm"] = "short"

        serializer = AccountRegistrationSerializer(data=data)

        self.assertFalse(serializer.is_valid())
        self.assertIn("password", serializer.errors)


class AccountSerializerTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user(
            username="profileuser",
            email="profile@example.com",
            password="SecurePass123!",
            role=User.Role.STUDENT,
        )

    def test_user_serializer_returns_account_information(self):
        serializer = UserSerializer(self.user)

        self.assertEqual(serializer.data["username"], "profileuser")
        self.assertEqual(serializer.data["email"], "profile@example.com")
        self.assertEqual(serializer.data["role"], User.Role.STUDENT)

    def test_password_is_not_exposed(self):
        serializer = UserSerializer(self.user)

        self.assertNotIn("password", serializer.data)


class AccountViewTests(TestCase):

    def setUp(self):
        self.factory = APIRequestFactory()

        self.user = User.objects.create_user(
            username="viewuser",
            email="view@example.com",
            password="SecurePass123!",
        )

    def test_registration_endpoint_creates_student(self):
        request = self.factory.post(
            "/register/",
            {
                "username": "newstudent",
                "first_name": "New",
                "last_name": "Student",
                "email": "newstudent@example.com",
                "phone_number": "08011112222",
                "password": "SecurePass123!",
                "password_confirm": "SecurePass123!",
            },
            format="json",
        )

        response = AccountRegistrationView.as_view()(request)

        self.assertEqual(response.status_code, 201)

        user = User.objects.get(username="newstudent")
        self.assertEqual(user.role, User.Role.STUDENT)
        self.assertTrue(user.check_password("SecurePass123!"))

    def test_current_user_endpoint_returns_authenticated_user(self):
        request = self.factory.get("/me/")
        force_authenticate(request, user=self.user)

        response = CurrentUserView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["username"], "viewuser")

    def test_profile_endpoint_returns_own_profile(self):
        request = self.factory.get("/profile/")
        force_authenticate(request, user=self.user)

        response = AccountProfileView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["email"], "view@example.com")


class AccountPermissionTests(TestCase):

    def setUp(self):
        self.owner = User.objects.create_user(
            username="owner",
            email="owner@example.com",
            password="SecurePass123!",
        )

        self.other_user = User.objects.create_user(
            username="other",
            email="other@example.com",
            password="SecurePass123!",
        )

        self.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="SecurePass123!",
            role=User.Role.ADMIN,
        )

        self.factory = APIRequestFactory()
        self.permission = IsAccountOwner()
        self.admin_permission = IsAccountAdministrator()

    def test_account_owner_can_access_own_account(self):
        request = self.factory.get("/")
        request.user = self.owner

        self.assertTrue(
            self.permission.has_object_permission(
                request, None, self.owner
            )
        )

    def test_user_cannot_access_another_account(self):
        request = self.factory.get("/")
        request.user = self.other_user

        self.assertFalse(
            self.permission.has_object_permission(
                request, None, self.owner
            )
        )

    def test_administrator_has_administrator_permission(self):
        request = self.factory.get("/")
        request.user = self.admin

        self.assertTrue(
            self.admin_permission.has_permission(request, None)
        )