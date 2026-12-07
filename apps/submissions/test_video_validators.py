
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from apps.submissions.validators import validate_video_upload
from apps.submissions.services import (
    validate_video_source,
    VideoSubmissionServiceError,
)
from apps.submissions.api.serializers import (
    VideoSubmissionCreateSerializer,
)


MP4_CONTENT = b"\x00\x00\x00\x18ftypisom" + b"\x00" * 24
MOV_CONTENT = b"\x00\x00\x00\x18ftypqt  " + b"\x00" * 24
WEBM_CONTENT = b"\x1a\x45\xdf\xa3" + b"\x00" * 24


class OversizedVideo:
    name = "large.mp4"
    size = 100 * 1024 * 1024 + 1

    def __init__(self):
        self.content = MP4_CONTENT
        self.position = 0

    def tell(self):
        return self.position

    def seek(self, position):
        self.position = position

    def read(self, size=-1):
        result = self.content[self.position:]
        if size >= 0:
            result = result[:size]
        self.position += len(result)
        return result


class VideoUploadValidatorTests(SimpleTestCase):

    def make_upload(self, name, content):
        return SimpleUploadedFile(
            name,
            content,
            content_type="application/octet-stream",
        )

    def test_accepts_mp4(self):
        upload = self.make_upload("competition.mp4", MP4_CONTENT)
        validate_video_upload(upload)

    def test_accepts_mov(self):
        upload = self.make_upload("competition.mov", MOV_CONTENT)
        validate_video_upload(upload)

    def test_accepts_webm(self):
        upload = self.make_upload("competition.webm", WEBM_CONTENT)
        validate_video_upload(upload)

    def test_rejects_unsupported_extension(self):
        upload = self.make_upload("competition.avi", MP4_CONTENT)

        with self.assertRaisesRegex(
            ValueError,
            "Unsupported video format",
        ):
            validate_video_upload(upload)

    def test_rejects_mismatched_file_signature(self):
        upload = self.make_upload(
            "competition.mp4",
            b"This is not a real video file.",
        )

        with self.assertRaisesRegex(
            ValueError,
            "does not match",
        ):
            validate_video_upload(upload)

    def test_rejects_files_over_100_mb(self):
        with self.assertRaisesRegex(
            ValueError,
            "cannot exceed 100 MB",
        ):
            validate_video_upload(OversizedVideo())

    def test_service_rejects_unsupported_video(self):
        upload = self.make_upload("competition.avi", MP4_CONTENT)

        with self.assertRaises(VideoSubmissionServiceError):
            validate_video_source(video_file=upload)

    def test_create_serializer_accepts_mp4(self):
        upload = self.make_upload("competition.mp4", MP4_CONTENT)

        serializer = VideoSubmissionCreateSerializer(
            data={
                "competition_id": 1,
                "title": "My Competition Video",
                "video_file": upload,
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_create_serializer_accepts_mov(self):
        upload = self.make_upload("competition.mov", MOV_CONTENT)

        serializer = VideoSubmissionCreateSerializer(
            data={
                "competition_id": 1,
                "title": "My Competition Video",
                "video_file": upload,
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_create_serializer_accepts_webm(self):
        upload = self.make_upload("competition.webm", WEBM_CONTENT)

        serializer = VideoSubmissionCreateSerializer(
            data={
                "competition_id": 1,
                "title": "My Competition Video",
                "video_file": upload,
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_create_serializer_rejects_unsupported_extension(self):
        upload = self.make_upload("competition.avi", MP4_CONTENT)

        serializer = VideoSubmissionCreateSerializer(
            data={
                "competition_id": 1,
                "title": "My Competition Video",
                "video_file": upload,
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("non_field_errors", serializer.errors)

    def test_create_serializer_rejects_mismatched_signature(self):
        upload = self.make_upload(
            "competition.mp4",
            b"This is not a real video file.",
        )

        serializer = VideoSubmissionCreateSerializer(
            data={
                "competition_id": 1,
                "title": "My Competition Video",
                "video_file": upload,
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("non_field_errors", serializer.errors)

