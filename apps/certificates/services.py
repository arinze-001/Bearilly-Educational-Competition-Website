
import hashlib
import io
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


NAVY = colors.HexColor("#101B35")
DARK_NAVY = colors.HexColor("#0A1226")
GOLD = colors.HexColor("#D4AF37")
LIGHT_GOLD = colors.HexColor("#F4D77A")
WHITE = colors.white
MUTED = colors.HexColor("#D5D9E2")
INK_BLUE = colors.HexColor("#8CB7FF")


def get_certificate_verification_url(certificate):
    """
    Build the public certificate verification URL.
    Configure BEARILLY_PUBLIC_URL in production settings.
    """

    base_url = getattr(
        settings,
        "BEARILLY_PUBLIC_URL",
        "http://127.0.0.1:8000",
    ).rstrip("/")

    return (
        f"{base_url}/api/v1/certificates/verify/"
        f"{certificate.reference}/"
    )


def _safe_text(value):
    """Return a clean printable string."""

    if value is None:
        return ""

    return str(value).strip()


def _draw_centered_fit(
    document,
    value,
    center_x,
    y,
    font_name,
    font_size,
    minimum_size=8,
    color=WHITE,
):
    """Draw centered text while reducing its size when necessary."""

    value = _safe_text(value)

    if not value:
        return

    current_size = font_size

    while current_size > minimum_size:
        document.setFont(font_name, current_size)

        if document.stringWidth(value, font_name, current_size) <= (
            220 * mm
        ):
            break

        current_size -= 1

    document.setFillColor(color)
    document.setFont(font_name, current_size)
    document.drawCentredString(center_x, y, value)


def _get_certificate_information(certificate, student):
    """Collect optional academic information without exposing raw marks."""

    result = certificate.examination_result
    winner = certificate.winner

    competition_name = ""
    examination_title = ""
    subject_name = ""
    division = ""
    achievement = ""

    if result is not None:
        competition = result.competition

        competition_name = _safe_text(
            getattr(competition, "name", "")
        )

        category = result.category

        if category is not None:
            division = _safe_text(
                getattr(category, "name", "")
            )

            if not division and hasattr(category, "get_level_display"):
                division = _safe_text(category.get_level_display())

        attempt = result.attempt
        examination = attempt.examination

        examination_title = _safe_text(
            getattr(examination, "title", "")
        )

        subject = getattr(examination, "subject", None)

        if subject is not None:
            subject_name = _safe_text(
                getattr(subject, "name", subject)
            )

        if result.percentage is not None:
            achievement = f"{result.percentage}%"

    elif winner is not None:
        competition = winner.competition

        competition_name = _safe_text(
            getattr(competition, "name", "")
        )

        finalist = winner.finalist
        category = getattr(finalist, "category", None)

        if category is not None:
            division = _safe_text(
                getattr(category, "name", "")
            )

            if not division and hasattr(category, "get_level_display"):
                division = _safe_text(category.get_level_display())

    if not division:
        if hasattr(student, "get_competition_category_display"):
            division = _safe_text(
                student.get_competition_category_display()
            )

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
        "division": division,
        "school": school_name,
        "class_level": class_level,
        "achievement": achievement,
    }


def _draw_information_item(
    document,
    x,
    y,
    label,
    value,
    item_width=105 * mm,
):
    """Draw one academic information field."""

    value = _safe_text(value)

    if not value:
        value = "Not specified"

    document.setFillColor(GOLD)
    document.setFont("Helvetica-Bold", 8)
    document.drawString(x, y, label.upper())

    document.setFillColor(WHITE)
    document.setFont("Helvetica", 10)

    available_width = item_width

    font_size = 10

    while font_size > 7:
        document.setFont("Helvetica", font_size)

        if document.stringWidth(
            value,
            "Helvetica",
            font_size,
        ) <= available_width:
            break

        font_size -= 1

    document.setFont("Helvetica", font_size)
    document.drawString(x, y - 13, value)


def _draw_unique_digital_mark(document, certificate, x, y):
    """
    Draw a deterministic certificate-specific digital mark.

    This is a decorative digital authentication mark.
    It is not a human signature or a claim that a named official signed.
    """

    seed = hashlib.sha256(
        str(certificate.reference).encode("utf-8")
    ).digest()

    document.saveState()

    document.setStrokeColor(INK_BLUE)
    document.setLineWidth(1.7)
    document.setLineCap(1)

    path = document.beginPath()

    start_x = x
    start_y = y

    path.moveTo(start_x, start_y)

    for index in range(4):
        offset = seed[index] / 255

        control_x_1 = start_x + (12 + offset * 14)
        control_y_1 = start_y + ((index % 2) * 10) - 4

        end_x = start_x + 24
        end_y = start_y + ((seed[index + 4] / 255) * 15) - 7

        control_x_2 = start_x + 16
        control_y_2 = end_y + ((seed[index + 8] / 255) * 12)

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

    document.drawPath(path, stroke=1, fill=0)

    document.setLineWidth(0.8)
    document.line(x - 2, y - 12, x + 105, y - 12)

    document.restoreState()

    mark_reference = hashlib.sha256(
        str(certificate.reference).encode("utf-8")
    ).hexdigest()[:12].upper()

    document.setFillColor(MUTED)
    document.setFont("Helvetica-Bold", 7)
    document.drawString(
        x,
        y - 25,
        "DIGITAL CERTIFICATE MARK",
    )

    document.setFillColor(GOLD)
    document.setFont("Helvetica", 6.5)
    document.drawString(
        x,
        y - 35,
        f"AUTHENTICATION REF: {mark_reference}",
    )


def generate_certificate_pdf(certificate, save_to_certificate=True):
    """
    Generate a professional BEARILLY landscape A4 certificate.

    Preserves the certificate number, reference, QR verification
    URL and existing PDF storage workflow.
    """

    student = certificate.student

    if student is None and certificate.winner_id:
        student = certificate.winner.finalist.student

    if student is None:
        raise FinaleServiceError(
            "This certificate has no associated student."
        )

    student_name = student.user.get_full_name().strip()

    if not student_name:
        student_name = student.user.username

    certificate_title = (
        certificate.get_certificate_type_display()
    )

    if certificate.issued_at is None:
        raise FinaleServiceError(
            "Certificate issue date has not been recorded."
        )

    information = _get_certificate_information(
        certificate,
        student,
    )

    verification_url = get_certificate_verification_url(
        certificate
    )

    qr = qrcode.QRCode(
        version=1,
        box_size=8,
        border=3,
    )

    qr.add_data(verification_url)
    qr.make(fit=True)

    qr_image = qr.make_image(
        fill_color="black",
        back_color="white",
    )

    qr_buffer = io.BytesIO()
    qr_image.save(qr_buffer, format="PNG")
    qr_buffer.seek(0)

    pdf_buffer = io.BytesIO()

    page_size = landscape(A4)

    document = canvas.Canvas(
        pdf_buffer,
        pagesize=page_size,
    )

    width, height = page_size
    center_x = width / 2

    # Background
    document.setFillColor(NAVY)
    document.rect(
        0,
        0,
        width,
        height,
        fill=1,
        stroke=0,
    )

    # Outer and inner gold borders
    document.setStrokeColor(GOLD)
    document.setLineWidth(3)

    document.roundRect(
        10 * mm,
        10 * mm,
        width - 20 * mm,
        height - 20 * mm,
        6 * mm,
        stroke=1,
        fill=0,
    )

    document.setStrokeColor(
        colors.HexColor("#806A32")
    )
    document.setLineWidth(0.8)

    document.roundRect(
        13 * mm,
        13 * mm,
        width - 26 * mm,
        height - 26 * mm,
        5 * mm,
        stroke=1,
        fill=0,
    )

    # Brand placeholder
    document.setFillColor(GOLD)
    document.setFont("Helvetica-Bold", 27)

    document.drawCentredString(
        center_x,
        height - 34 * mm,
        "BEARILLY",
    )

    document.setFillColor(WHITE)
    document.setFont("Helvetica-Bold", 10)

    document.drawCentredString(
        center_x,
        height - 42 * mm,
        "EDUCATIONAL COMPETITION",
    )

    document.setStrokeColor(GOLD)
    document.setLineWidth(1)

    document.line(
        center_x - 45 * mm,
        height - 47 * mm,
        center_x + 45 * mm,
        height - 47 * mm,
    )

    # Certificate title
    _draw_centered_fit(
        document,
        certificate_title.upper(),
        center_x,
        height - 61 * mm,
        "Helvetica-Bold",
        19,
        minimum_size=12,
        color=LIGHT_GOLD,
    )

    document.setFillColor(WHITE)
    document.setFont("Helvetica", 11)

    document.drawCentredString(
        center_x,
        height - 75 * mm,
        "This certificate is proudly presented to",
    )

    # Student name
    _draw_centered_fit(
        document,
        student_name,
        center_x,
        height - 91 * mm,
        "Helvetica-Bold",
        25,
        minimum_size=14,
        color=LIGHT_GOLD,
    )

    document.setFillColor(MUTED)
    document.setFont("Helvetica", 9)

    document.drawCentredString(
        center_x,
        height - 101 * mm,
        (
            "In recognition of academic participation "
            "and achievement"
        ),
    )

    # Academic information
    left_x = 28 * mm
    right_x = 155 * mm

    row_one = height - 119 * mm
    row_two = height - 137 * mm
    row_three = height - 155 * mm

    _draw_information_item(
        document,
        left_x,
        row_one,
        "Competition",
        information["competition"],
        112 * mm,
    )

    _draw_information_item(
        document,
        right_x,
        row_one,
        "Examination",
        information["examination"],
        110 * mm,
    )

    _draw_information_item(
        document,
        left_x,
        row_two,
        "Subject",
        information["subject"],
        112 * mm,
    )

    _draw_information_item(
        document,
        right_x,
        row_two,
        "Division",
        information["division"],
        110 * mm,
    )

    _draw_information_item(
        document,
        left_x,
        row_three,
        "School",
        information["school"],
        112 * mm,
    )

    _draw_information_item(
        document,
        right_x,
        row_three,
        "Class",
        information["class_level"],
        110 * mm,
    )

    # Achievement — same alignment and styling as other information headings.
    if information["achievement"]:
        _draw_information_item(
            document,
            left_x,
            height - 164 * mm,
            "Achievement",
            information["achievement"],
            112 * mm,
        )

    # Unique certificate-specific digital mark
    _draw_unique_digital_mark(
        document,
        certificate,
        30 * mm,
        35 * mm,
    )

    # Certificate number and issue date
    document.setFillColor(WHITE)
    document.setFont("Helvetica-Bold", 8)

    document.drawString(
        150 * mm,
        32 * mm,
        f"CERTIFICATE NO: {certificate.certificate_number}",
    )

    issue_date = timezone.localtime(
        certificate.issued_at
    ).strftime("%d %B %Y")

    document.setFillColor(MUTED)
    document.setFont("Helvetica", 8)

    document.drawString(
        150 * mm,
        24 * mm,
        f"DATE ISSUED: {issue_date}",
    )

    # QR verification
    document.drawImage(
        ImageReader(qr_buffer),
        width - 48 * mm,
        19 * mm,
        width=25 * mm,
        height=25 * mm,
        preserveAspectRatio=True,
    )

    document.setFillColor(GOLD)
    document.setFont("Helvetica-Bold", 6.5)

    document.drawCentredString(
        width - 35.5 * mm,
        15 * mm,
        "SCAN TO VERIFY",
    )

    document.showPage()
    document.save()

    pdf_buffer.seek(0)
    pdf_content = pdf_buffer.getvalue()

    # Preview mode: return PDF bytes without changing the certificate.
    if not save_to_certificate:
        return pdf_content

    # Official mode: preserve the existing storage workflow.
    filename = (
        f"{certificate.certificate_number}.pdf"
    )

    certificate.file.save(
        filename,
        ContentFile(pdf_content),
        save=False,
    )

    certificate.save(update_fields=["file"])

    return certificate


@transaction.atomic
def approve_completion_certificate(
    certificate_id,
    administrator,
):
    """
    Approve and issue an eligible examination certificate.
    Supports Completion and Outstanding Achievement.
    """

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


@transaction.atomic
def issue_approved_certificate_pdf(
    certificate_id,
    administrator,
):
    """
    Recover an already-approved certificate whose PDF
    has not yet been generated.

    Preserves its existing certificate number and reference.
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


@transaction.atomic
def reject_completion_certificate(
    certificate_id,
    administrator,
    reason,
):
    """
    Reject a pending certificate application.
    """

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
