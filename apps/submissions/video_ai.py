
import json
import math
import shutil
import subprocess
import tempfile

from contextlib import contextmanager
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from apps.integrations.models import (
    IntegrationConnection,
    IntegrationProvider,
)
from apps.integrations.services.base import IntegrationConnectionError
from apps.integrations.services.openai import OpenAIConnector

from apps.submissions.models import (
    AIVideoAssessment,
    VideoSubmission,
)
from apps.submissions.services import (
    VideoSubmissionServiceError,
    prepare_ai_video_assessment,
    record_ai_video_assessment,
)


MAX_VIDEO_SIZE_BYTES = 100 * 1024 * 1024
MAX_FRAMES = 8
MAX_FRAME_DIMENSION = 768
FFMPEG_TIMEOUT_SECONDS = 90

DEFAULT_ASSESSMENT_RUBRIC = {
    "criteria": [
        {
            "name": "Creativity and originality",
            "description": (
                "Visible creativity, originality, and thoughtful "
                "presentation."
            ),
        },
        {
            "name": "Competition relevance",
            "description": (
                "How clearly the visible presentation relates to "
                "the competition brief."
            ),
        },
        {
            "name": "Communication and presentation",
            "description": (
                "Clarity, organization, and effectiveness of the "
                "visual presentation."
            ),
        },
        {
            "name": "Effort and execution",
            "description": (
                "Visible preparation, completeness, and execution."
            ),
        },
    ]
}


class VideoAIAssessmentError(Exception):
    """Raised when automated video assessment fails."""


def get_connected_openai_connection():
    """Retrieve the active, successfully connected OpenAI integration."""

    try:
        provider = IntegrationProvider.objects.get(
            slug="openai",
            is_available=True,
        )
    except IntegrationProvider.DoesNotExist as exc:
        raise VideoAIAssessmentError(
            "OpenAI integration provider is not configured."
        ) from exc

    connection = (
        IntegrationConnection.objects.filter(
            provider=provider,
            is_active=True,
            status=IntegrationConnection.Status.CONNECTED,
        )
        .order_by("-updated_at")
        .first()
    )

    if connection is None:
        raise VideoAIAssessmentError(
            "No active, connected OpenAI integration was found."
        )

    try:
        connector = OpenAIConnector(connection)
    except IntegrationConnectionError as exc:
        raise VideoAIAssessmentError(
            "Unable to initialize the OpenAI integration."
        ) from exc

    return connector, connection.configuration or {}


@contextmanager
def get_video_file_path(submission):
    """
    Provide a usable local video path for assessment.

    Local filesystem storage uses its existing file path.
    Cloudinary storage downloads the video into a temporary directory.

    Temporary Cloudinary downloads are automatically deleted when
    assessment processing finishes or raises an exception.
    """

    if not submission.video_file:
        raise VideoAIAssessmentError(
            "This submission does not contain an uploaded video file. "
            "External video URLs are not supported by this assessment "
            "workflow yet."
        )

    storage = submission.video_file.storage

    # Cloudinary or another storage backend with download_to support.
    if hasattr(storage, "download_to"):
        try:
            with tempfile.TemporaryDirectory(
                prefix="bearilly_video_download_"
            ) as temporary_directory:

                destination = (
                    Path(temporary_directory)
                    / "assessment_video.mp4"
                )

                file_path = Path(
                    storage.download_to(
                        submission.video_file.name,
                        destination,
                    )
                ).resolve()

                if not file_path.is_file():
                    raise VideoAIAssessmentError(
                        "The cloud video could not be downloaded."
                    )

                file_size = file_path.stat().st_size

                if file_size == 0:
                    raise VideoAIAssessmentError(
                        "The downloaded video file is empty."
                    )

                if file_size > MAX_VIDEO_SIZE_BYTES:
                    raise VideoAIAssessmentError(
                        "The video exceeds the maximum assessment "
                        "size of 100 MB."
                    )

                yield file_path

        except VideoAIAssessmentError:
            raise

        except Exception as exc:
            raise VideoAIAssessmentError(
                "Unable to download the video from cloud storage."
            ) from exc

        return

    # Existing local filesystem storage.
    try:
        file_path = Path(submission.video_file.path).resolve()
        media_root = Path(settings.MEDIA_ROOT).resolve()

    except (ValueError, NotImplementedError, OSError) as exc:
        raise VideoAIAssessmentError(
            "Unable to access the uploaded video file."
        ) from exc

    try:
        file_path.relative_to(media_root)

    except ValueError as exc:
        raise VideoAIAssessmentError(
            "The video file is outside the configured media directory."
        ) from exc

    if not file_path.is_file():
        raise VideoAIAssessmentError(
            "The uploaded video file could not be found."
        )

    try:
        file_size = file_path.stat().st_size

    except OSError as exc:
        raise VideoAIAssessmentError(
            "Unable to inspect the uploaded video file."
        ) from exc

    if file_size > MAX_VIDEO_SIZE_BYTES:
        raise VideoAIAssessmentError(
            "The video exceeds the maximum assessment size of 100 MB."
        )

    if file_size == 0:
        raise VideoAIAssessmentError(
            "The uploaded video file is empty."
        )

    yield file_path


def get_video_duration(video_path):
    """Read video duration using ffprobe."""

    ffprobe = shutil.which("ffprobe")

    if not ffprobe:
        raise VideoAIAssessmentError(
            "FFprobe is not installed or is not available in PATH."
        )

    command = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(video_path),
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=20,
            check=True,
        )

        duration = float(result.stdout.strip())

    except (
        subprocess.SubprocessError,
        ValueError,
        OSError,
    ) as exc:
        raise VideoAIAssessmentError(
            "Unable to determine the video duration."
        ) from exc

    if not math.isfinite(duration) or duration <= 0:
        raise VideoAIAssessmentError(
            "The uploaded video has an invalid duration."
        )

    return duration


def extract_video_frames(video_path):
    """Extract up to eight representative JPEG frames locally."""

    ffmpeg = shutil.which("ffmpeg")

    if not ffmpeg:
        raise VideoAIAssessmentError(
            "FFmpeg is not installed or is not available in PATH."
        )

    duration = get_video_duration(video_path)

    frame_count = min(MAX_FRAMES, max(1, int(duration)))

    timestamps = [
        duration * (index + 1) / (frame_count + 1)
        for index in range(frame_count)
    ]

    extracted_frames = []

    with tempfile.TemporaryDirectory(
        prefix="bearilly_video_ai_"
    ) as temporary_directory:

        for index, timestamp in enumerate(timestamps):
            output_path = (
                Path(temporary_directory)
                / f"frame_{index:02d}.jpg"
            )

            command = [
                ffmpeg,
                "-hide_banner",
                "-loglevel",
                "error",
                "-ss",
                str(timestamp),
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                "-vf",
                (
                    f"scale={MAX_FRAME_DIMENSION}:"
                    f"{MAX_FRAME_DIMENSION}:"
                    "force_original_aspect_ratio=decrease"
                ),
                "-q:v",
                "5",
                "-y",
                str(output_path),
            ]

            try:
                subprocess.run(
                    command,
                    capture_output=True,
                    timeout=FFMPEG_TIMEOUT_SECONDS,
                    check=True,
                )

                if not output_path.is_file():
                    continue

                frame_data = output_path.read_bytes()

            except (
                subprocess.SubprocessError,
                OSError,
            ) as exc:
                raise VideoAIAssessmentError(
                    "Unable to extract representative video frames."
                ) from exc

            if frame_data:
                extracted_frames.append({
                    "timestamp_seconds": round(timestamp, 2),
                    "image_bytes": frame_data,
                })

    if not extracted_frames:
        raise VideoAIAssessmentError(
            "No readable video frames could be extracted."
        )

    return extracted_frames, duration


def build_assessment_prompt(
    submission,
    frame_count,
    timestamps,
    configuration,
):
    """Build assessment instructions using configured criteria."""

    rubric = configuration.get(
        "video_assessment_rubric",
        DEFAULT_ASSESSMENT_RUBRIC,
    )

    try:
        rubric_json = json.dumps(
            rubric,
            ensure_ascii=False,
        )

    except (TypeError, ValueError) as exc:
        raise VideoAIAssessmentError(
            "The configured video assessment rubric is invalid."
        ) from exc

    return f"""
You are assisting with BEARILLY Educational Competition video review.

Competition: {submission.competition.name}

Competition description:
{submission.competition.description or "No competition description supplied."}

Submission title:
{submission.title}

Student description:
{submission.description or "No student description supplied."}

Assessment criteria:
{rubric_json}

You are evaluating a limited visual sample of a video, not the complete
video. The images represent timestamps in seconds: {timestamps}.

Number of sampled frames: {frame_count}

Important assessment rules:

1. Evaluate only what is visible in the supplied frames.
2. Do not claim to have heard audio or dialogue.
3. Do not infer facts that are not supported by the frames.
4. Do not infer a student's age, identity, background, or personal traits.
5. Do not treat missing evidence in sampled frames as proof that an
   activity did not happen elsewhere in the video.
6. Explain uncertainty and limitations.
7. Treat the supplied rubric as assessment guidance, not as permission
   to invent official competition rules.
8. Recommend human review. Never approve or reject the student.
9. The score is an AI-generated preliminary assessment, not an official
   competition result.

Return a valid JSON object with this structure:

{{
  "score": 0,
  "decision": "NEEDS_HUMAN_REVIEW",
  "summary": "Brief assessment summary",
  "criteria": [
    {{
      "name": "Criterion name",
      "score": 0,
      "observation": "Evidence visible in the sampled frames"
    }}
  ],
  "strengths": [],
  "areas_for_human_review": [],
  "limitations": [
    "Only sampled video frames were assessed; audio and unseen moments were not evaluated."
  ]
}}

The overall score and every criterion score must be between 0 and 100.

The decision must be NEEDS_HUMAN_REVIEW.

Return JSON only.
""".strip()


def parse_assessment_response(output_text):
    """Parse and strictly validate the structured AI assessment."""

    try:
        result = json.loads(output_text)

    except (TypeError, ValueError) as exc:
        raise VideoAIAssessmentError(
            "OpenAI returned an invalid JSON assessment."
        ) from exc

    if not isinstance(result, dict):
        raise VideoAIAssessmentError(
            "OpenAI returned an invalid assessment structure."
        )

    try:
        score = float(result["score"])

    except (KeyError, TypeError, ValueError) as exc:
        raise VideoAIAssessmentError(
            "The AI assessment did not contain a valid score."
        ) from exc

    if not math.isfinite(score) or not 0 <= score <= 100:
        raise VideoAIAssessmentError(
            "The AI assessment score is outside the permitted range."
        )

    summary = result.get("summary", "")

    if not isinstance(summary, str):
        raise VideoAIAssessmentError(
            "The AI assessment summary is invalid."
        )

    criteria = result.get("criteria", [])
    strengths = result.get("strengths", [])
    areas = result.get("areas_for_human_review", [])
    limitations = result.get("limitations", [])

    if not isinstance(criteria, list):
        raise VideoAIAssessmentError(
            "The AI assessment criteria format is invalid."
        )

    for criterion in criteria:
        if not isinstance(criterion, dict):
            raise VideoAIAssessmentError(
                "An AI assessment criterion is invalid."
            )

        if not isinstance(criterion.get("name"), str):
            raise VideoAIAssessmentError(
                "An AI assessment criterion has no valid name."
            )

        if not isinstance(criterion.get("observation"), str):
            raise VideoAIAssessmentError(
                "An AI assessment criterion has no valid observation."
            )

        try:
            criterion_score = float(criterion["score"])

        except (KeyError, TypeError, ValueError) as exc:
            raise VideoAIAssessmentError(
                "An AI assessment criterion has an invalid score."
            ) from exc

        if (
            not math.isfinite(criterion_score)
            or not 0 <= criterion_score <= 100
        ):
            raise VideoAIAssessmentError(
                "An AI assessment criterion score is outside the "
                "permitted range."
            )

    for values in (strengths, areas, limitations):
        if not isinstance(values, list) or not all(
            isinstance(item, str) for item in values
        ):
            raise VideoAIAssessmentError(
                "The AI assessment contains invalid list values."
            )

    return {
        "score": score,
        "summary": summary,
        "criteria": criteria,
        "strengths": strengths,
        "areas_for_human_review": areas,
        "limitations": limitations,
    }


def record_assessment_failure(submission_id, error_message):
    """
    Record a technical failure while preserving AI_PROCESSING status.

    The existing prepare service permits retrying an assessment whose
    decision is ERROR.
    """

    with transaction.atomic():
        try:
            assessment = (
                AIVideoAssessment.objects.select_for_update()
                .get(submission_id=submission_id)
            )

        except AIVideoAssessment.DoesNotExist:
            return

        submission = assessment.submission

        if submission.status != VideoSubmission.Status.AI_PROCESSING:
            return

        assessment.decision = AIVideoAssessment.Decision.ERROR
        assessment.error_message = str(error_message)[:5000]
        assessment.assessed_at = timezone.now()

        assessment.save(
            update_fields=[
                "decision",
                "error_message",
                "assessed_at",
                "updated_at",
            ]
        )


def run_video_ai_assessment(submission_id):
    """
    Execute the OpenAI video-frame assessment workflow.

    Supports both local filesystem storage and Cloudinary storage.

    Successful AI assessments always enter human review.
    Technical failures remain retryable.
    """

    try:
        submission = VideoSubmission.objects.select_related(
            "competition",
            "student",
        ).get(pk=submission_id)

    except VideoSubmission.DoesNotExist as exc:
        raise VideoAIAssessmentError(
            "Video submission does not exist."
        ) from exc

    try:
        # Download and validate the video BEFORE changing its status.
        # The temporary download remains available throughout processing.
        with get_video_file_path(submission) as file_path:

            # Initialize the AI integration after video validation.
            connector, configuration = (
                get_connected_openai_connection()
            )

            # Only now mark the submission as AI_PROCESSING.
            try:
                prepare_ai_video_assessment(
                    submission_id=submission_id
                )

            except VideoSubmissionServiceError as exc:
                raise VideoAIAssessmentError(str(exc)) from exc

            extracted_frames, duration = extract_video_frames(
                file_path
            )

            timestamps = [
                frame["timestamp_seconds"]
                for frame in extracted_frames
            ]

            prompt = build_assessment_prompt(
                submission=submission,
                frame_count=len(extracted_frames),
                timestamps=timestamps,
                configuration=configuration,
            )

            response = connector.assess_video_frames(
                frames=[
                    frame["image_bytes"]
                    for frame in extracted_frames
                ],
                assessment_prompt=prompt,
            )

            assessment_result = parse_assessment_response(
                response["output_text"]
            )

            assessment_details = {
                "summary": assessment_result["summary"],
                "criteria": assessment_result["criteria"],
                "strengths": assessment_result["strengths"],
                "areas_for_human_review": (
                    assessment_result["areas_for_human_review"]
                ),
                "limitations": assessment_result["limitations"],
                "video_duration_seconds": round(duration, 2),
                "sampled_frame_count": len(extracted_frames),
                "sampled_timestamps_seconds": timestamps,
                "assessment_method": "sampled_frame_visual_analysis",
                "human_review_required": True,
                "official_result": False,
            }

            assessment = record_ai_video_assessment(
                submission_id=submission_id,
                decision=(
                    AIVideoAssessment.Decision.NEEDS_HUMAN_REVIEW
                ),
                provider="OpenAI",
                model_version=response["model"],
                assessment_reference=response["response_id"],
                score=assessment_result["score"],
                assessment_details=assessment_details,
            )

            return {
                "submission_id": submission_id,
                "assessment_id": assessment.id,
                "decision": assessment.decision,
                "score": str(assessment.score),
                "provider": assessment.provider,
                "model_version": assessment.model_version,
                "status": VideoSubmission.Status.UNDER_REVIEW,
                "human_review_required": True,
            }

    except VideoAIAssessmentError as exc:
        record_assessment_failure(submission_id, str(exc))
        raise

    except IntegrationConnectionError as exc:
        message = (
            str(exc).strip()
            or "The OpenAI assessment service encountered an error."
        )

        record_assessment_failure(submission_id, message)

        raise VideoAIAssessmentError(message) from exc

    except Exception as exc:
        message = (
            "An unexpected error occurred during video assessment. "
            "The administrator may retry the assessment."
        )

        record_assessment_failure(submission_id, message)

        raise VideoAIAssessmentError(message) from exc
