
import hashlib
import io
import math
import os
import uuid

import qrcode
from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from apps.finale.models import Certificate
from apps.results.models import ExaminationResult
from apps.finale.services import (
    FinaleServiceError,
    require_finale_administrator,
)


# ============================================================
# BEARILLY CERTIFICATE DESIGN COLORS
# ============================================================

NAVY = colors.HexColor("#071A38")
DEEP_BLUE = colors.HexColor("#061329")
GOLD = colors.HexColor("#D5A52A")
LIGHT_GOLD = colors.HexColor("#F6D978")
CREAM = colors.HexColor("#FFFDF5")
INK = colors.HexColor("#10264B")
MUTED = colors.HexColor("#59647A")
INK_BLUE = colors.HexColor("#8CB7FF")


# ============================================================
# CERTIFICATE VERIFICATION
# ============================================================

def get_certificate_verification_url(certificate):
    """Build the public certificate verification URL."""

    base_url = getattr(
        settings,
        "BEARILLY_PUBLIC_URL",
        "http://127.0.0.1:8000",
    ).rstrip("/")

    return (
        f"{base_url}/api/v1/certificates/verify/"
        f"{certificate.reference}/"
    )


# ============================================================
# TEXT HELPERS
# ============================================================

def _safe_text(value):
    """Return a clean printable string."""

    if value is None:
        return ""

    return str(value).strip()


def _fit_text(
    pdf,
    text,
    x,
    y,
    max_width,
    font,
    size,
    minimum=7,
    color=INK,
):
    """Fit centered text within a maximum width."""

    text = _safe_text(text)

    if not text:
        return

    while size > minimum:
        pdf.setFont(font, size)

        if pdf.stringWidth(text, font, size) <= max_width:
            break

        size -= 0.5

    pdf.setFillColor(color)
    pdf.setFont(font, size)
    pdf.drawCentredString(x, y, text)


def _draw_centered_fit(
    document,
    value,
    center_x,
    y,
    font_name,
    font_size,
    minimum_size=8,
    color=CREAM,
):
    """Compatibility helper for centered fitted text."""

    _fit_text(
        document,
        value,
        center_x,
        y,
        220 * mm,
        font_name,
        font_size,
        minimum_size,
        color,
    )


# ============================================================
# GOLD STAR
# ============================================================

def _gold_star(pdf, x, y, size=5):

    pdf.saveState()
    pdf.setFillColor(GOLD)

    path = pdf.beginPath()

    for i in range(10):
        angle = math.radians(90 + i * 36)

        radius = size if i % 2 == 0 else size * 0.42

        px = x + radius * math.cos(angle)
        py = y + radius * math.sin(angle)

        if i == 0:
            path.moveTo(px, py)
        else:
            path.lineTo(px, py)

    path.close()

    pdf.drawPath(path, fill=1, stroke=0)

    pdf.restoreState()


# ============================================================
# CERTIFICATE INFORMATION
# ============================================================

def _get_certificate_information(certificate, student):
    """
    Collect academic information.

    Raw marks and fractions are deliberately excluded.
    """

    result = certificate.examination_result
    winner = certificate.winner

    competition_name = ""
    examination_title = ""
    subject_name = ""
    academic_level = ""
    achievement = ""

    if result is not None:

        competition = result.competition

        competition_name = _safe_text(
            getattr(competition, "name", "")
        )

        category = result.category

        if category is not None:

            get_level_display = getattr(
                category,
                "get_level_display",
                None,
            )

            if callable(get_level_display):
                academic_level = _safe_text(
                    get_level_display()
                )

        attempt = result.attempt
        examination = attempt.examination

        examination_title = _safe_text(
            getattr(examination, "title", "")
        )

        subject = getattr(
            examination,
            "subject",
            None,
        )

        if subject is not None:
            subject_name = _safe_text(
                getattr(subject, "name", "")
            )

        if result.percentage is not None:
            achievement = (
                f"{float(result.percentage):.2f}%"
            )

    elif winner is not None:

        competition = winner.competition

        competition_name = _safe_text(
            getattr(competition, "name", "")
        )

        finalist = winner.finalist

        category = getattr(
            finalist,
            "category",
            None,
        )

        if category is not None:

            get_level_display = getattr(
                category,
                "get_level_display",
                None,
            )

            if callable(get_level_display):
                academic_level = _safe_text(
                    get_level_display()
                )

    if not academic_level:

        get_category_display = getattr(
            student,
            "get_competition_category_display",
            None,
        )

        if callable(get_category_display):
            academic_level = _safe_text(
                get_category_display()
            )

    # Remove repeated competition name from examination title.
    if examination_title and competition_name:

        normalized_title = examination_title

        if normalized_title.startswith(competition_name):

            normalized_title = normalized_title[
                len(competition_name):
            ].strip()

            normalized_title = normalized_title.lstrip(
                "–—-: "
            )

        examination_title = normalized_title

    school_name = _safe_text(
        getattr(student, "school_name", "")
    )

    class_level = _safe_text(
        getattr(student, "class_level", "")
    )

    return {
        "competition": competition_name,
        "examination": examination_title,
        "subject": subject_name,
        "academic_level": academic_level,
        "school": school_name,
        "class_level": class_level,
        "achievement": achievement,
    }


# ============================================================
# EXISTING INFORMATION DRAWING HELPER
# ============================================================

def _draw_information_item(
    document,
    x,
    y,
    label,
    value,
    item_width=112 * mm,
):
    """Draw a consistently styled academic information field."""

    value = _safe_text(value) or "Not specified"

    document.setFillColor(GOLD)
    document.setFont("Helvetica-Bold", 8)

    document.drawString(
        x,
        y,
        f"{label.upper()}:",
    )

    font_size = 9

    while font_size > 7:

        document.setFont("Helvetica", font_size)

        if document.stringWidth(
            value,
            "Helvetica",
            font_size,
        ) <= item_width:
            break

        font_size -= 0.5

    document.setFillColor(CREAM)
    document.setFont("Helvetica", font_size)

    document.drawString(
        x,
        y - 13,
        value,
    )


# ============================================================
# EXISTING ACHIEVEMENT CALLOUT HELPER
# ============================================================

def _draw_achievement_callout(
    document,
    center_x,
    y,
    achievement,
):
    """Compatibility helper for the previous certificate design."""

    if not achievement:
        return

    box_width = 94 * mm
    box_height = 18 * mm

    box_x = center_x - (box_width / 2)
    box_y = y - 3 * mm

    document.saveState()

    document.setFillColor(DEEP_BLUE)
    document.setStrokeColor(GOLD)
    document.setLineWidth(1.2)

    document.roundRect(
        box_x,
        box_y,
        box_width,
        box_height,
        4 * mm,
        fill=1,
        stroke=1,
    )

    document.setFillColor(LIGHT_GOLD)
    document.setFont("Helvetica-Bold", 21)

    document.drawCentredString(
        center_x,
        box_y + 9 * mm,
        achievement,
    )

    document.setFillColor(MUTED)
    document.setFont("Helvetica-Bold", 6.5)

    document.drawCentredString(
        center_x,
        box_y + 3 * mm,
        "FINAL ACHIEVEMENT",
    )

    document.restoreState()


# ============================================================
# DIGITAL AUTHENTICATION MARK
# ============================================================

def _draw_unique_digital_mark(
    document,
    certificate,
    x,
    y,
):
    """
    Legacy decorative authentication helper.

    Retained for compatibility with any existing references.
    It is not called by the new production PDF generator.
    """

    seed = hashlib.sha256(
        str(certificate.reference).encode("utf-8")
    ).digest()

    signature_x = x - 3 * mm

    document.saveState()

    document.setStrokeColor(INK_BLUE)
    document.setLineWidth(1.5)
    document.setLineCap(1)

    path = document.beginPath()

    start_x = signature_x
    start_y = y

    path.moveTo(start_x, start_y)

    for index in range(4):

        offset = seed[index] / 255

        control_x_1 = start_x + (4 + offset * 5)

        control_y_1 = start_y + (
            (index % 2) * 4
        ) - 2

        end_x = start_x + 8

        end_y = start_y + (
            (seed[index + 4] / 255) * 6
        ) - 3

        control_x_2 = start_x + 6

        control_y_2 = end_y + (
            (seed[index + 8] / 255) * 5
        )

        path.curveTo(
            control_x_1,
            control_y_1,
            control_x_2,
            control_y_2,
            end_x,
            end_y,
        )

        start_x = end_x
        start_y = end_y

    document.drawPath(
        path,
        stroke=1,
        fill=0,
    )

    document.restoreState()

    signature_width = 32

    signature_center_x = (
        signature_x + signature_width / 2
    )

    document.setFillColor(INK)
    document.setFont("Helvetica-Bold", 6.5)

    document.drawCentredString(
        signature_center_x,
        y - 9 * mm,
        "Digital Mark",
    )

    mark_reference = hashlib.sha256(
        str(certificate.reference).encode("utf-8")
    ).hexdigest()[:12].upper()

    authentication_x = x + 48 * mm

    document.setFillColor(NAVY)
    document.setFont("Helvetica-Bold", 6.5)

    document.drawString(
        authentication_x,
        y + 2 * mm,
        "DIGITAL CERTIFICATE MARK",
    )

    document.setFillColor(MUTED)
    document.setFont("Helvetica", 6)

    document.drawString(
        authentication_x,
        y - 6 * mm,
        f"AUTHENTICATION REF: {mark_reference}",
    )


# ============================================================
# APPROVED BEARILLY CERTIFICATE PDF GENERATOR
# ============================================================

def generate_certificate_pdf(
    certificate,
    save_to_certificate=True,
):
    """
    Generate the approved BEARILLY reference-design certificate.

    The approved reference artwork is used as the full-page
    background. Student and examination details are generated
    dynamically by redesign_preview_v2.py.

    Preserves:
    - Existing certificate number.
    - Existing certificate reference.
    - Existing verification URL.
    - Existing PDF storage workflow.
    - Existing approval and recovery workflows.

    Preview mode returns PDF bytes without saving the file.
    """

    # --------------------------------------------------------
    # IMPORT APPROVED DESIGN GENERATOR
    # --------------------------------------------------------

    # Local import avoids a circular import because the preview
    # generator imports helper functions from this module.
    from apps.certificates.redesign_preview_v2 import (
        generate_redesign_preview,
    )

    # --------------------------------------------------------
    # VALIDATE STUDENT
    # --------------------------------------------------------

    student = certificate.student

    if student is None and certificate.winner_id:
        student = certificate.winner.finalist.student

    if student is None:
        raise FinaleServiceError(
            "This certificate has no associated student."
        )

    # --------------------------------------------------------
    # VALIDATE ISSUE DATE
    # --------------------------------------------------------

    if certificate.issued_at is None:
        raise FinaleServiceError(
            "Certificate issue date has not been recorded."
        )

    # --------------------------------------------------------
    # GENERATE APPROVED REFERENCE-DESIGN PDF
    # --------------------------------------------------------

    try:
        pdf_content = generate_redesign_preview(certificate)

    except FinaleServiceError:
        raise

    except Exception as exc:
        raise FinaleServiceError(
            f"Certificate PDF generation failed: {exc}"
        ) from exc

    if not pdf_content:
        raise FinaleServiceError(
            "The certificate PDF could not be generated."
        )

    # --------------------------------------------------------
    # PREVIEW MODE
    # --------------------------------------------------------

    if not save_to_certificate:
        return pdf_content

    # --------------------------------------------------------
    # SAVE OFFICIAL CERTIFICATE PDF
    # --------------------------------------------------------

    filename = (
        f"{certificate.certificate_number}.pdf"
    )

    certificate.file.save(
        filename,
        ContentFile(pdf_content),
        save=False,
    )

    certificate.save(
        update_fields=["file"]
    )

    return certificate


# ============================================================
# APPROVE COMPLETION CERTIFICATE
# ============================================================

@transaction.atomic
def approve_completion_certificate(
    certificate_id,
    administrator,
):
    """Approve and issue an eligible examination certificate."""

    require_finale_administrator(administrator)

    certificate = (
        Certificate.objects
        .select_for_update()
        .select_related(
            "student__user",
            "examination_result",
        )
        .filter(pk=certificate_id)
        .first()
    )

    if certificate is None:
        raise FinaleServiceError(
            "Certificate application not found."
        )

    if (
        certificate.approval_status
        != Certificate.ApprovalStatus.PENDING
    ):
        raise FinaleServiceError(
            "Only pending certificate applications can be approved."
        )

    if not certificate.is_valid:
        raise FinaleServiceError(
            "This certificate has been revoked."
        )

    allowed_types = (
        Certificate.CertificateType.COMPLETION,
        Certificate.CertificateType.OUTSTANDING_ACHIEVEMENT,
    )

    if certificate.certificate_type not in allowed_types:
        raise FinaleServiceError(
            "Unsupported certificate type."
        )

    result = certificate.examination_result

    if (
        result is None
        or result.qualification_status
        != ExaminationResult.QualificationStatus.PASSED
        or result.graded_at is None
    ):
        raise FinaleServiceError(
            "The examination result is not eligible for certification."
        )

    if certificate.student_id != result.student_id:
        raise FinaleServiceError(
            "Certificate student does not match the examination result."
        )

    now = timezone.now()

    certificate.approval_status = (
        Certificate.ApprovalStatus.APPROVED
    )

    certificate.approved_by = administrator
    certificate.approved_at = now
    certificate.issued_at = now

    certificate.save(
        update_fields=[
            "approval_status",
            "approved_by",
            "approved_at",
            "issued_at",
        ]
    )

    return generate_certificate_pdf(certificate)


# ============================================================
# RECOVER APPROVED CERTIFICATE PDF
# ============================================================

@transaction.atomic
def issue_approved_certificate_pdf(
    certificate_id,
    administrator,
):
    """
    Recover an already-approved certificate whose PDF
    has not yet been generated.
    """

    require_finale_administrator(administrator)

    certificate = (
        Certificate.objects
        .select_for_update()
        .select_related(
            "student__user",
            "examination_result",
            "winner__finalist__student__user",
        )
        .filter(pk=certificate_id)
        .first()
    )

    if certificate is None:
        raise FinaleServiceError(
            "Certificate not found."
        )

    if (
        certificate.approval_status
        != Certificate.ApprovalStatus.APPROVED
    ):
        raise FinaleServiceError(
            "Only approved certificates can be recovered."
        )

    if not certificate.is_valid:
        raise FinaleServiceError(
            "This certificate has been revoked."
        )

    if certificate.examination_result is not None:

        result = certificate.examination_result

        if (
            result.qualification_status
            != ExaminationResult.QualificationStatus.PASSED
            or result.graded_at is None
        ):
            raise FinaleServiceError(
                "The examination result is not eligible for certification."
            )

        if certificate.student_id != result.student_id:
            raise FinaleServiceError(
                "Certificate student does not match the examination result."
            )

    if (
        certificate.student_id is None
        and certificate.winner_id is None
    ):
        raise FinaleServiceError(
            "This certificate has no associated student or winner."
        )

    update_fields = []

    if certificate.approved_at is None:
        certificate.approved_at = timezone.now()
        update_fields.append("approved_at")

    if certificate.approved_by_id is None:
        certificate.approved_by = administrator
        update_fields.append("approved_by")

    if certificate.issued_at is None:
        certificate.issued_at = timezone.now()
        update_fields.append("issued_at")

    if update_fields:

        certificate.save(
            update_fields=update_fields
        )

    if (
        certificate.file
        and certificate.file.storage.exists(
            certificate.file.name
        )
    ):
        return certificate

    return generate_certificate_pdf(certificate)


# ============================================================
# REJECT COMPLETION CERTIFICATE
# ============================================================

@transaction.atomic
def reject_completion_certificate(
    certificate_id,
    administrator,
    reason,
):
    """Reject a pending certificate application."""

    require_finale_administrator(administrator)

    certificate = (
        Certificate.objects
        .select_for_update()
        .filter(pk=certificate_id)
        .first()
    )

    if certificate is None:
        raise FinaleServiceError(
            "Certificate application not found."
        )

    if (
        certificate.approval_status
        != Certificate.ApprovalStatus.PENDING
    ):
        raise FinaleServiceError(
            "Only pending applications can be rejected."
        )

    if not reason or not reason.strip():
        raise FinaleServiceError(
            "A rejection reason is required."
        )

    certificate.approval_status = (
        Certificate.ApprovalStatus.REJECTED
    )

    certificate.approved_by = administrator
    certificate.approved_at = timezone.now()
    certificate.rejection_reason = reason.strip()

    certificate.save(
        update_fields=[
            "approval_status",
            "approved_by",
            "approved_at",
            "rejection_reason",
        ]
    )

    return certificate


# ============================================================
# CREATE COMPLETION CERTIFICATE APPLICATION
# ============================================================

@transaction.atomic
def create_completion_certificate_application(result):
    """
    Create a pending Completion certificate application
    for an eligible examination result.

    Existing applications are returned instead of duplicated.
    """

    if not isinstance(result, ExaminationResult):
        result = ExaminationResult.objects.get(id=result)

    if (
        result.qualification_status
        != ExaminationResult.QualificationStatus.PASSED
        or result.graded_at is None
    ):
        return None

    certificate, created = Certificate.objects.get_or_create(
        examination_result=result,
        defaults={
            "student": result.student,
            "certificate_type": (
                Certificate.CertificateType.COMPLETION
            ),
            "approval_status": (
                Certificate.ApprovalStatus.PENDING
            ),
            "certificate_number": (
                f"BRL-CERT-{uuid.uuid4().hex[:16].upper()}"
            ),
            "is_valid": True,
        },
    )

    return certificate
