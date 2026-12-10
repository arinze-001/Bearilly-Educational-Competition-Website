from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.test import APIClient


User = get_user_model()


class ProfilePictureAPITests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="picturestudent",
            email="picturestudent@example.com",
            password="SecurePassword123!",
            role=User.Role.STUDENT,
            is_email_verified=True,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.media_directory = TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)

    def test_uploaded_picture_can_be_loaded_from_private_picture_endpoint(self):
        image_buffer = BytesIO()
        Image.new("RGB", (2, 2), color=(20, 40, 60)).save(
            image_buffer,
            format="PNG",
        )
        image_content = image_buffer.getvalue()
        upload = SimpleUploadedFile(
            "profile.png",
            image_content,
            content_type="image/png",
        )

        with override_settings(MEDIA_ROOT=self.media_directory.name):
            update_response = self.client.patch(
                "/api/v1/accounts/profile/",
                {"profile_picture": upload},
                format="multipart",
            )
            picture_response = self.client.get(
                "/api/v1/accounts/profile/picture/"
            )

            self.assertEqual(update_response.status_code, 200)
            self.assertEqual(
                update_response.data["profile_picture_url"],
                "http://testserver/api/v1/accounts/profile/picture/",
            )
            self.assertEqual(picture_response.status_code, 200)
            self.assertEqual(
                picture_response["Content-Type"],
                "image/png",
            )
            self.assertEqual(
                b"".join(picture_response.streaming_content),
                image_content,
            )
            self.assertEqual(
                picture_response["Cache-Control"],
                "private, no-store",
            )

    def test_picture_endpoint_requires_authentication(self):
        response = APIClient().get("/api/v1/accounts/profile/picture/")

        self.assertEqual(response.status_code, 401)
