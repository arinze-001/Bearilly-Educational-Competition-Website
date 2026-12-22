import os

import cloudinary.uploader
from cloudinary.utils import cloudinary_url
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

from apps.submissions.storage import configure_cloudinary


@deconstructible
class CloudinaryProductImageStorage(Storage):

    def _public_id(self, name):
        path = name.replace("\\", "/").lstrip("/")
        return os.path.splitext(path)[0]

    def _save(self, name, content):
        configure_cloudinary()

        content.seek(0)

        cloudinary.uploader.upload(
            content,
            resource_type="image",
            public_id=self._public_id(name),
            overwrite=True,
            invalidate=True,
        )

        return name.replace("\\", "/")

    def _open(self, name, mode="rb"):
        raise NotImplementedError(
            "Product images are served directly from Cloudinary."
        )

    def exists(self, name):
        return False

    def get_available_name(self, name, max_length=None):
        return name.replace("\\", "/")

    def url(self, name):
        configure_cloudinary()

        extension = os.path.splitext(name)[1].lstrip(".")

        url, _ = cloudinary_url(
            self._public_id(name),
            resource_type="image",
            secure=True,
            format=extension or None,
        )

        return url

    def delete(self, name):
        configure_cloudinary()

        cloudinary.uploader.destroy(
            self._public_id(name),
            resource_type="image",
            invalidate=True,
        )
