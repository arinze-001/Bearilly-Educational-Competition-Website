import re
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase, override_settings

from apps.students.models import StudentProfile


User = get_user_model()


@override_settings(DEBUG=True)
class SeedDemoDataTests(TestCase):
    def test_seeded_demo_credentials_can_log_in(self):
        output = StringIO()
        call_command("seed_demo_data", stdout=output)
        credentials = re.findall(
            r"username=(\S+) password=(\S+)",
            output.getvalue(),
        )

        self.assertEqual(len(credentials), 3)
        self.assertEqual(User.objects.count(), 3)
        self.assertEqual(StudentProfile.objects.count(), 2)

        for username, password in credentials:
            user = User.objects.get(username=username)
            self.assertTrue(user.is_active)
            self.assertTrue(user.is_email_verified)

            response = self.client.post(
                "/api/v1/accounts/login/",
                {"username": username, "password": password},
                content_type="application/json",
            )

            self.assertEqual(response.status_code, 200)
