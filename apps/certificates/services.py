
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
from reportlab.pdfgen import canvas

from apps.finale.models import Certificate
from apps.results.models import ExaminationResult
from apps.finale.services import (
    FinaleServiceError,
    require_finale_administrator,
)


def get_certificate_verification_url(certificate):
    """
    Build the public verification URL.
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


def generate_certificate_pdf(certificate):
    """
    Generate a BEARILLY certificate PDF with a QR code.
    """

    student = certificate.student

    if student is None and certificate.winner_id:
        student = (
            certificate.winner.finalist.student
        )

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

    from reportlab.lib.utils import ImageReader

    pdf_buffer = io.BytesIO()

    page_size = landscape(A4)

    document = canvas.Canvas(
        pdf_buffer,
        pagesize=page_size,
    )

    width, height = page_size

    document.setFillColor(colors.HexColor("#101B35"))
    document.rect(
        0,
        0,
        width,
        height,
        fill=1,
        stroke=0,
    )

    document.setStrokeColor(
        colors.HexColor("#D4AF37")
    )
    document.setLineWidth(5)

    document.roundRect(
        12 * mm,
        12 * mm,
        width - 24 * mm,
        height - 24 * mm,
        8 * mm,
        stroke=1,
        fill=0,
    )

    document.setFillColor(
        colors.HexColor("#D4AF37")
    )
    document.setFont("Helvetica-Bold", 25)

    document.drawCentredString(
        width / 2,
        height - 35 * mm,
        "BEARILLY",
    )

    document.setFillColor(colors.white)
    document.setFont("Helvetica-Bold", 18)

    document.drawCentredString(
        width / 2,
        height - 50 * mm,
        "EDUCATIONAL COMPETITION",
    )

    document.setFillColor(
        colors.HexColor("#D4AF37")
    )
    document.setFont("Helvetica-Bold", 21)

    document.drawCentredString(
        width / 2,
        height - 75 * mm,
        certificate_title.upper(),
    )

    document.setFillColor(colors.white)
    document.setFont("Helvetica", 13)

    document.drawCentredString(
        width / 2,
        height - 95 * mm,
        "This certificate is proudly presented to",
    )

    document.setFillColor(
        colors.HexColor("#F4D77A")
    )
    document.setFont("Helvetica-Bold", 25)

    document.drawCentredString(
        width / 2,
        height - 115 * mm,
        student_name,
    )

    document.setFillColor(colors.white)
    document.setFont("Helvetica", 12)

    document.drawCentredString(
        width / 2,
        height - 132 * mm,
        f"Student ID: {student.registration_number}",
    )

    document.drawCentredString(
        width / 2,
        height - 144 * mm,
        "For successful participation and achievement in BEARILLY.",
    )

    document.setFont("Helvetica-Bold", 10)
    document.drawString(
        25 * mm,
        28 * mm,
        f"Certificate No: {certificate.certificate_number}",
    )

    document.setFont("Helvetica", 9)
    document.drawString(
        25 * mm,
        20 * mm,
        f"Issued: {timezone.localtime(certificate.issued_at).strftime('%d %B %Y')}",
    )

    document.drawImage(
        ImageReader(qr_buffer),
        width - 48 * mm,
        22 * mm,
        width=25 * mm,
        height=25 * mm,
        preserveAspectRatio=True,
    )

    document.setFont("Helvetica", 7)
    document.drawRightString(
        width - 20 * mm,
        16 * mm,
        "SCAN TO VERIFY",
    )

    document.showPage()
    document.save()

    pdf_buffer.seek(0)

    filename = (
        f"{certificate.certificate_number}.pdf"
    )

    certificate.file.save(
        filename,
        ContentFile(pdf_buffer.getvalue()),
        save=False,
    )

    certificate.save(update_fields=["file"])

    return certificate


@transaction.atomic
def approve_completion_certificate(
    certificate_id,
    administrator,
):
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

    if certificate.approval_status != Certificate.ApprovalStatus.PENDING:
        raise FinaleServiceError(
            "Only pending certificate applications can be approved."
        )

    if not certificate.is_valid:
        raise FinaleServiceError(
            "This certificate has been revoked."
        )

    if certificate.certificate_type != Certificate.CertificateType.COMPLETION:
        raise FinaleServiceError(
            "This approval workflow is for completion certificates only."
        )

    if (
        certificate.examination_result is None
        or certificate.examination_result.qualification_status
        != "PASSED"
        or certificate.examination_result.graded_at is None
    ):
        raise FinaleServiceError(
            "The examination result is not eligible for certification."
        )

    certificate.approval_status = Certificate.ApprovalStatus.APPROVED
    certificate.approved_by = administrator
    certificate.approved_at = timezone.now()
    certificate.issued_at = timezone.now()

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
def reject_completion_certificate(
    certificate_id,
    administrator,
    reason,
):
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

    if certificate.approval_status != Certificate.ApprovalStatus.PENDING:
        raise FinaleServiceError(
            "Only pending applications can be rejected."
        )

    if not reason or not reason.strip():
        raise FinaleServiceError(
            "A rejection reason is required."
        )

    certificate.approval_status = Certificate.ApprovalStatus.REJECTED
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
    Create a pending completion certificate application
    for an eligible examination result.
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


