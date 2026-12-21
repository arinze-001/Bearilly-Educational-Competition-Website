
import os
import urllib.request
from pathlib import Path

import cloudinary
import cloudinary.uploader
from cloudinary.utils import cloudinary_url
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible


MAX_VIDEO_SIZE_BYTES = 100 * 1024 * 1024


def configure_cloudinary():
    """Configure Cloudinary using environment credentials."""

    cloud_name = os.getenv("CLOUDINARY_CLOUD_NAME")
    api_key = os.getenv("CLOUDINARY_API_KEY")
    api_secret = os.getenv("CLOUDINARY_API_SECRET")

    if not all([cloud_name, api_key, api_secret]):
        raise RuntimeError(
            "Cloudinary credentials are missing from the environment."
        )

    cloudinary.config(
        cloud_name=cloud_name,
        api_key=api_key,
        api_secret=api_secret,
        secure=True,
    )


@deconstructible
class CloudinaryVideoStorage(Storage):
    """
    Dedicated Cloudinary storage for BEARILLY assessment videos.

    Original database filenames remain unchanged.
    """

    def _public_id(self, name):
        path = name.replace("\\", "/").lstrip("/")
        return os.path.splitext(path)[0]

    def _save(self, name, content):
        configure_cloudinary()

        public_id = self._public_id(name)

        content.seek(0)

        result = cloudinary.uploader.upload(
            content,
            resource_type="video",
            public_id=public_id,
            overwrite=True,
            invalidate=True,
        )

        if result.get("resource_type") != "video":
            raise RuntimeError(
                "Cloudinary did not store the upload as a video."
            )

        return name.replace("\\", "/")

    def _open(self, name, mode="rb"):
        raise NotImplementedError(
            "Use the Cloudinary URL to access stored videos."
        )

    def exists(self, name):
        # Preserve original database filenames.
        # Uploads intentionally replace the matching Cloudinary asset.
        return False

    def get_available_name(self, name, max_length=None):
        return name.replace("\\", "/")

    def url(self, name):
        configure_cloudinary()

        url, _ = cloudinary_url(
            self._public_id(name),
            resource_type="video",
            secure=True,
            format="mp4",
        )

        return url

    def download_to(self, name, destination):
        """
        Download a Cloudinary video to a temporary local file.

        Used by FFmpeg during AI video assessment.
        """

        video_url = self.url(name)

        request = urllib.request.Request(
            video_url,
            headers={
                "User-Agent": "BEARILLY-Video-Assessment",
            },
        )

        total_size = 0

        try:
            with urllib.request.urlopen(
                request,
                timeout=60,
            ) as response:

                content_length = response.headers.get(
                    "Content-Length"
                )

                if content_length:
                    try:
                        if int(content_length) > MAX_VIDEO_SIZE_BYTES:
                            raise RuntimeError(
                                "Video exceeds the 100 MB assessment limit."
                            )
                    except ValueError:
                        pass

                with open(destination, "wb") as output:
                    while True:
                        chunk = response.read(1024 * 1024)

                        if not chunk:
                            break

                        total_size += len(chunk)

                        if total_size > MAX_VIDEO_SIZE_BYTES:
                            raise RuntimeError(
                                "Video exceeds the 100 MB assessment limit."
                            )

                        output.write(chunk)

        except Exception:
            Path(destination).unlink(missing_ok=True)
            raise

        if total_size == 0:
            Path(destination).unlink(missing_ok=True)

            raise RuntimeError(
                "Downloaded video is empty."
            )

        return Path(destination)

    def delete(self, name):
        configure_cloudinary()

        cloudinary.uploader.destroy(
            self._public_id(name),
            resource_type="video",
            invalidate=True,
        )
