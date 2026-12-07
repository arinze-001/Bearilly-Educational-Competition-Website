
from pathlib import Path


MAX_VIDEO_SIZE_BYTES = 100 * 1024 * 1024

ALLOWED_VIDEO_EXTENSIONS = {
    ".mp4",
    ".mov",
    ".webm",
}

VIDEO_SIGNATURES = {
    ".mp4": lambda header: (
        len(header) >= 8 and header[4:8] == b"ftyp"
    ),
    ".mov": lambda header: (
        len(header) >= 8 and header[4:8] == b"ftyp"
    ),
    ".webm": lambda header: (
        header.startswith(b"\x1a\x45\xdf\xa3")
    ),
}


def validate_video_upload(video_file):
    """
    Validate uploaded video size, extension and file signature.

    Accepted uploads: MP4, MOV and WebM.
    """

    if video_file is None:
        return

    if video_file.size > MAX_VIDEO_SIZE_BYTES:
        raise ValueError("Video file cannot exceed 100 MB.")

    extension = Path(video_file.name).suffix.lower()

    if extension not in ALLOWED_VIDEO_EXTENSIONS:
        raise ValueError(
            "Unsupported video format. Upload MP4, MOV or WebM only."
        )

    original_position = None

    try:
        if hasattr(video_file, "tell"):
            original_position = video_file.tell()

        video_file.seek(0)
        header = video_file.read(16)

    except (OSError, AttributeError, ValueError):
        raise ValueError("The uploaded video file could not be validated.")

    finally:
        try:
            if original_position is not None:
                video_file.seek(original_position)
            else:
                video_file.seek(0)
        except (OSError, AttributeError, ValueError):
            pass

    signature_check = VIDEO_SIGNATURES[extension]

    if not signature_check(header):
        raise ValueError(
            "The uploaded file does not match its declared video format."
        )
