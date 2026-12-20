
import hashlib
import io
import os

import cv2
import numpy as np
import qrcode

from PIL import Image

from django.utils import timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from reportlab.pdfbase.pdfmetrics import stringWidth

from apps.certificates.services import (
    _get_certificate_information,
    _safe_text,
    get_certificate_verification_url,
)


# ============================================================
# BEARILLY CERTIFICATE CONFIGURATION
# ============================================================

ASSETS_DIR = os.path.join(os.path.dirname(__file__), "assets")

REFERENCE_FILE = os.path.join(
    ASSETS_DIR,
    "bearilly_certificate_reference.png.webp",
)

MASCOT_FILE = os.path.join(
    ASSETS_DIR,
    "bearilly_mascot.png",
)

PAGE_WIDTH, PAGE_HEIGHT = landscape(A4)

NAVY = colors.HexColor("#10264B")
DARK_NAVY = colors.HexColor("#071A38")
GOLD = colors.HexColor("#C69A3A")
LIGHT_GOLD = colors.HexColor("#E8D5A5")
CREAM = colors.HexColor("#FBF8EF")
WHITE = colors.white
GREY = colors.HexColor("#657087")
DARK = colors.HexColor("#26344A")


# ============================================================
# COORDINATE HELPERS
# Top-origin positions are converted exactly once.
# ============================================================

def Y(top):
    return PAGE_HEIGHT - top


def center_text(
    pdf,
    text,
    x,
    y,
    font,
    size,
    color,
    max_width=None,
):
    """
    Draw centered text.

    IMPORTANT:
    y is already a PDF coordinate.
    Do not convert it with Y() again.
    """

    text = _safe_text(text)

    if not text:
        return

    size = float(size)

    if max_width:
        while (
            size > 6
            and stringWidth(text, font, size) > max_width
        ):
            size -= 0.5

    pdf.setFillColor(color)
    pdf.setFont(font, size)
    pdf.drawCentredString(x, y, text)


def left_text(
    pdf,
    text,
    x,
    y,
    font,
    size,
    color,
):
    """Draw left-aligned text using PDF coordinates."""

    text = _safe_text(text)

    if not text:
        return

    pdf.setFillColor(color)
    pdf.setFont(font, size)
    pdf.drawString(x, y, text)


def line(
    pdf,
    x1,
    top1,
    x2,
    top2,
    color=GOLD,
    width=1,
):
    """Draw a line using top-origin coordinates."""

    pdf.setStrokeColor(color)
    pdf.setLineWidth(width)

    pdf.line(
        x1,
        Y(top1),
        x2,
        Y(top2),
    )


def star(pdf, cx, cy, radius, color=GOLD):
    """Draw a five-point star using PDF coordinates."""

    from math import cos, sin, pi

    points = []

    for i in range(10):
        angle = pi / 2 + i * pi / 5

        r = (
            radius
            if i % 2 == 0
            else radius * 0.42
        )

        points.append((
            cx + cos(angle) * r,
            cy + sin(angle) * r,
        ))

    path = pdf.beginPath()
    path.moveTo(*points[0])

    for point in points[1:]:
        path.lineTo(*point)

    path.close()

    pdf.setFillColor(color)
    pdf.drawPath(path, fill=1, stroke=0)


# ============================================================
# ORIGINAL BRAND HEADER
# Extract only the BEARILLY header artwork.
# Never reuse the old full certificate background.
# ============================================================

def _get_brand_header():

    if not os.path.exists(REFERENCE_FILE):
        raise FileNotFoundError(
            f"Original reference artwork missing: {REFERENCE_FILE}"
        )

    with Image.open(REFERENCE_FILE) as source:
        image = source.convert("RGBA")

    # Original reference: 1536 x 1024.
    # This crop contains the BEARILLY header and tagline.
    crop = image.crop((
        570,
        45,
        1240,
        275,
    ))

    pixels = np.array(crop).copy()

    corner_samples = [
        pixels[0, 0, :3],
        pixels[0, -1, :3],
        pixels[-1, 0, :3],
        pixels[-1, -1, :3],
    ]

    background = np.median(
        np.array(corner_samples),
        axis=0,
    )

    rgb = pixels[:, :, :3].astype(np.int16)

    distance = np.sqrt(
        np.sum(
            (rgb - background) ** 2,
            axis=2,
        )
    )

    brightness = rgb.mean(axis=2)

    # Remove pale background pixels only.
    remove = (
        (distance < 38)
        & (brightness > 165)
    )

    pixels[remove, 3] = 0

    crop = Image.fromarray(pixels)

    buffer = io.BytesIO()

    crop.save(
        buffer,
        format="PNG",
    )

    buffer.seek(0)

    return buffer


# ============================================================
# MASCOT BACKGROUND REMOVAL
# Original mascot is RGB, not transparent.
# ============================================================

def _get_mascot():

    if not os.path.exists(MASCOT_FILE):
        raise FileNotFoundError(
            f"BEARILLY mascot missing: {MASCOT_FILE}"
        )

    with Image.open(MASCOT_FILE) as source:
        image = source.convert("RGB")

    rgb = np.array(image)

    bgr = cv2.cvtColor(
        rgb,
        cv2.COLOR_RGB2BGR,
    )

    height, width = bgr.shape[:2]

    mask = np.zeros(
        (height, width),
        np.uint8,
    )

    rectangle = (
        5,
        5,
        width - 10,
        height - 10,
    )

    background_model = np.zeros(
        (1, 65),
        np.float64,
    )

    foreground_model = np.zeros(
        (1, 65),
        np.float64,
    )

    cv2.grabCut(
        bgr,
        mask,
        rectangle,
        background_model,
        foreground_model,
        5,
        cv2.GC_INIT_WITH_RECT,
    )

    alpha = np.where(
        (mask == cv2.GC_FGD)
        | (mask == cv2.GC_PR_FGD),
        255,
        0,
    ).astype(np.uint8)

    rgba = Image.fromarray(rgb).convert("RGBA")

    rgba.putalpha(
        Image.fromarray(alpha)
    )

    buffer = io.BytesIO()

    rgba.save(
        buffer,
        format="PNG",
    )

    buffer.seek(0)

    return buffer


# ============================================================
# STUDENT AND CERTIFICATE INFORMATION
# ============================================================

def _get_student(certificate):

    student = certificate.student

    if student is None and certificate.winner_id:
        student = certificate.winner.finalist.student

    if student is None:
        raise ValueError(
            "Certificate has no associated student."
        )

    return student


def _get_student_name(student):

    name = student.user.get_full_name().strip()

    if not name:
        name = student.user.username

    return _safe_text(name).title()


def _get_authentication_reference(certificate):

    return hashlib.sha256(
        str(certificate.reference).encode("utf-8")
    ).hexdigest()[:12].upper()


# ============================================================
# QR CODE
# ============================================================

def _create_qr(certificate):

    verification_url = get_certificate_verification_url(
        certificate
    )

    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=3,
    )

    qr.add_data(verification_url)
    qr.make(fit=True)

    image = qr.make_image(
        fill_color="black",
        back_color="white",
    ).convert("RGB")

    buffer = io.BytesIO()

    image.save(
        buffer,
        format="PNG",
    )

    buffer.seek(0)

    return buffer


# ============================================================
# VECTOR BACKGROUND
# ============================================================

def _draw_background(pdf):

    pdf.setFillColor(CREAM)

    pdf.rect(
        0,
        0,
        PAGE_WIDTH,
        PAGE_HEIGHT,
        fill=1,
        stroke=0,
    )

    # Outer navy border.
    pdf.setStrokeColor(NAVY)
    pdf.setLineWidth(2.2)

    pdf.roundRect(
        12,
        12,
        PAGE_WIDTH - 24,
        PAGE_HEIGHT - 24,
        9,
        fill=0,
        stroke=1,
    )

    # Inner gold border.
    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(0.8)

    pdf.roundRect(
        17,
        17,
        PAGE_WIDTH - 34,
        PAGE_HEIGHT - 34,
        7,
        fill=0,
        stroke=1,
    )

    # Subtle decorative watermark curves.
    pdf.saveState()

    pdf.setStrokeColor(
        colors.HexColor("#EFE8D7")
    )

    pdf.setLineWidth(0.35)

    for i in range(12):

        x = 45 + i * 65

        pdf.arc(
            x,
            90,
            x + 100,
            420,
            15,
            150,
        )

    pdf.restoreState()

    # Top-left navy ribbon.
    pdf.setFillColor(NAVY)

    path = pdf.beginPath()

    path.moveTo(18, PAGE_HEIGHT - 18)
    path.lineTo(190, PAGE_HEIGHT - 18)
    path.lineTo(150, PAGE_HEIGHT - 43)
    path.lineTo(18, PAGE_HEIGHT - 43)

    path.close()

    pdf.drawPath(
        path,
        fill=1,
        stroke=0,
    )

    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(2)

    pdf.line(
        18,
        PAGE_HEIGHT - 46,
        150,
        PAGE_HEIGHT - 46,
    )

    # Bottom-right navy corner wave.
    pdf.setFillColor(NAVY)

    path = pdf.beginPath()

    path.moveTo(PAGE_WIDTH - 18, 18)
    path.lineTo(PAGE_WIDTH - 155, 18)

    path.curveTo(
        PAGE_WIDTH - 105,
        48,
        PAGE_WIDTH - 65,
        70,
        PAGE_WIDTH - 18,
        92,
    )

    path.close()

    pdf.drawPath(
        path,
        fill=1,
        stroke=0,
    )

    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(2)

    pdf.arc(
        PAGE_WIDTH - 180,
        10,
        PAGE_WIDTH - 10,
        115,
        190,
        115,
    )


# ============================================================
# BRAND HEADER AND TOP-RIGHT BANNER
# ============================================================

def _draw_header(pdf, brand_buffer):

    pdf.drawImage(
        ImageReader(brand_buffer),
        205,
        Y(122),
        width=405,
        height=115,
        preserveAspectRatio=True,
        anchor="c",
        mask="auto",
    )

    # Top-right bookmark banner.
    x = PAGE_WIDTH - 118
    top = 19
    width = 91
    height = 139

    pdf.setFillColor(NAVY)
    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(1.5)

    path = pdf.beginPath()

    path.moveTo(x, Y(top))
    path.lineTo(x + width, Y(top))
    path.lineTo(x + width, Y(top + height - 13))
    path.lineTo(x + width / 2, Y(top + height))
    path.lineTo(x, Y(top + height - 13))

    path.close()

    pdf.drawPath(
        path,
        fill=1,
        stroke=1,
    )

    center_text(
        pdf,
        "Building",
        x + width / 2,
        Y(top + 37),
        "Times-Roman",
        11,
        WHITE,
    )

    center_text(
        pdf,
        "Brighter",
        x + width / 2,
        Y(top + 53),
        "Times-Bold",
        13,
        WHITE,
    )

    center_text(
        pdf,
        "Futures",
        x + width / 2,
        Y(top + 69),
        "Times-Bold",
        13,
        WHITE,
    )

    center_text(
        pdf,
        "Together",
        x + width / 2,
        Y(top + 96),
        "Times-Italic",
        14,
        LIGHT_GOLD,
    )

    line(
        pdf,
        x + 16,
        top + 104,
        x + width - 16,
        top + 104,
        GOLD,
        1,
    )


# ============================================================
# BEAR MEDALLION
# ============================================================

def _draw_medallion(pdf, mascot_buffer):

    cx = 100
    cy = Y(210)

    pdf.setFillColor(GOLD)
    pdf.circle(
        cx,
        cy,
        66,
        fill=1,
        stroke=0,
    )

    pdf.setFillColor(NAVY)
    pdf.circle(
        cx,
        cy,
        61,
        fill=1,
        stroke=0,
    )

    pdf.setFillColor(LIGHT_GOLD)
    pdf.circle(
        cx,
        cy,
        56,
        fill=1,
        stroke=0,
    )

    pdf.setFillColor(CREAM)
    pdf.circle(
        cx,
        cy,
        51,
        fill=1,
        stroke=0,
    )

    # Mascot.
    pdf.drawImage(
        ImageReader(mascot_buffer),
        cx - 37,
        cy - 39,
        width=74,
        height=91,
        preserveAspectRatio=True,
        anchor="c",
        mask="auto",
    )

    # Navy ribbon.
    pdf.setFillColor(NAVY)

    pdf.roundRect(
        cx - 51,
        cy - 52,
        102,
        17,
        4,
        fill=1,
        stroke=0,
    )

    center_text(
        pdf,
        "BEARILLY EDUCATIONAL",
        cx,
        cy - 46,
        "Helvetica-Bold",
        7,
        GOLD,
        94,
    )


# ============================================================
# TITLE PLAQUE
# ============================================================

def _draw_title_plaque(pdf):

    x = 190
    top = 151
    width = 440
    height = 57

    pdf.setFillColor(NAVY)
    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(2)

    pdf.roundRect(
        x,
        Y(top + height),
        width,
        height,
        12,
        fill=1,
        stroke=1,
    )

    pdf.setStrokeColor(LIGHT_GOLD)
    pdf.setLineWidth(0.6)

    pdf.roundRect(
        x + 5,
        Y(top + height - 5),
        width - 10,
        height - 10,
        9,
        fill=0,
        stroke=1,
    )

    center_text(
        pdf,
        "CERTIFICATE",
        PAGE_WIDTH / 2,
        Y(top + 29),
        "Times-Bold",
        27,
        LIGHT_GOLD,
    )

    center_text(
        pdf,
        "OF ACHIEVEMENT",
        PAGE_WIDTH / 2,
        Y(top + 46),
        "Times-Bold",
        10,
        WHITE,
    )


# ============================================================
# MAIN CERTIFICATE GENERATOR
# ============================================================

def generate_redesign_preview(certificate):

    if certificate.issued_at is None:
        raise ValueError(
            "Certificate issue date is missing."
        )

    student = _get_student(certificate)

    info = _get_certificate_information(
        certificate,
        student,
    )

    student_name = _get_student_name(student)

    competition = (
        _safe_text(info.get("competition"))
        or "BEARILLY Educational Competition"
    )

    achievement = (
        _safe_text(info.get("achievement"))
        or "Not specified"
    )

    subject = (
        _safe_text(info.get("subject"))
        or "Not specified"
    )

    class_level = (
        _safe_text(info.get("class_level"))
        or "Not specified"
    )

    issue_date = timezone.localtime(
        certificate.issued_at
    ).strftime("%d %B %Y")

    certificate_number = _safe_text(
        getattr(
            certificate,
            "certificate_number",
            "",
        )
    )

    auth_reference = _get_authentication_reference(
        certificate
    )

    # Prepare artwork.
    brand_buffer = _get_brand_header()
    mascot_buffer = _get_mascot()
    qr_buffer = _create_qr(certificate)

    output = io.BytesIO()

    pdf = canvas.Canvas(
        output,
        pagesize=(PAGE_WIDTH, PAGE_HEIGHT),
    )

    pdf.setTitle(
        f"BEARILLY Certificate - {certificate_number}"
    )

    pdf.setAuthor(
        "BEARILLY Educational Competition"
    )

    # --------------------------------------------------------
    # BACKGROUND AND BRANDING
    # --------------------------------------------------------

    _draw_background(pdf)
    _draw_header(pdf, brand_buffer)
    _draw_medallion(pdf, mascot_buffer)
    _draw_title_plaque(pdf)

    # --------------------------------------------------------
    # CERTIFICATION STATEMENT
    # --------------------------------------------------------

    center_text(
        pdf,
        "This is to certify that",
        PAGE_WIDTH / 2,
        Y(226),
        "Times-Roman",
        13,
        DARK,
    )

    # --------------------------------------------------------
    # STUDENT NAME
    # --------------------------------------------------------

    center_text(
        pdf,
        student_name,
        PAGE_WIDTH / 2,
        Y(260),
        "Times-Bold",
        27,
        NAVY,
        PAGE_WIDTH - 250,
    )

    line(
        pdf,
        190,
        270,
        PAGE_WIDTH - 190,
        270,
        GOLD,
        1.2,
    )

    star(
        pdf,
        PAGE_WIDTH / 2,
        Y(270),
        5,
    )

    # --------------------------------------------------------
    # SUCCESS STATEMENT
    # --------------------------------------------------------

    center_text(
        pdf,
        "has successfully achieved an outstanding performance in the",
        PAGE_WIDTH / 2,
        Y(293),
        "Times-Roman",
        11,
        DARK,
        PAGE_WIDTH - 180,
    )

    # --------------------------------------------------------
    # COMPETITION TITLE
    # --------------------------------------------------------

    center_text(
        pdf,
        competition,
        PAGE_WIDTH / 2,
        Y(316),
        "Times-Bold",
        16,
        NAVY,
        PAGE_WIDTH - 190,
    )

    # --------------------------------------------------------
    # ACHIEVEMENT PILL
    # --------------------------------------------------------

    pill_x = PAGE_WIDTH / 2 - 145
    pill_y = Y(365)
    pill_width = 290
    pill_height = 34

    pdf.setFillColor(NAVY)
    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(1.8)

    pdf.roundRect(
        pill_x,
        pill_y,
        pill_width,
        pill_height,
        16,
        fill=1,
        stroke=1,
    )

    pdf.setStrokeColor(LIGHT_GOLD)
    pdf.setLineWidth(0.5)

    pdf.roundRect(
        pill_x + 4,
        pill_y + 4,
        pill_width - 8,
        pill_height - 8,
        12,
        fill=0,
        stroke=1,
    )

    center_text(
        pdf,
        f"Achievement: {achievement}",
        PAGE_WIDTH / 2,
        Y(353),
        "Times-Bold",
        15,
        LIGHT_GOLD,
        pill_width - 24,
    )

    # --------------------------------------------------------
    # SUBJECT, CLASS AND DATE
    # --------------------------------------------------------

    details_top = 397

    details = [
        f"Subject: {subject}",
        f"Class: {class_level}",
        f"Date: {issue_date}",
    ]

    positions = [
        PAGE_WIDTH * 0.23,
        PAGE_WIDTH * 0.50,
        PAGE_WIDTH * 0.77,
    ]

    for detail, x in zip(details, positions):

        center_text(
            pdf,
            detail,
            x,
            Y(details_top),
            "Helvetica-Bold",
            9,
            NAVY,
            PAGE_WIDTH * 0.27,
        )

    # Vertical gold separators.
    for x in [
        PAGE_WIDTH * 0.365,
        PAGE_WIDTH * 0.635,
    ]:

        line(
            pdf,
            x,
            388,
            x,
            402,
            GOLD,
            1,
        )

    # --------------------------------------------------------
    # CERTIFICATE NUMBER
    # --------------------------------------------------------

    left_text(
        pdf,
        "Certificate No:",
        43,
        Y(446),
        "Helvetica-Bold",
        8,
        NAVY,
    )

    pdf.setFillColor(LIGHT_GOLD)
    pdf.setStrokeColor(GOLD)

    pdf.roundRect(
        43,
        Y(466),
        180,
        16,
        7,
        fill=1,
        stroke=1,
    )

    center_text(
        pdf,
        certificate_number,
        133,
        Y(461),
        "Helvetica-Bold",
        8,
        NAVY,
        170,
    )

    # --------------------------------------------------------
    # QR CODE
    # --------------------------------------------------------

    qr_size = 22 * mm

    qr_x = PAGE_WIDTH / 2 - qr_size / 2
    qr_y = 30

    pdf.setFillColor(WHITE)
    pdf.setStrokeColor(GOLD)
    pdf.setLineWidth(1)

    pdf.roundRect(
        qr_x - 4,
        qr_y - 4,
        qr_size + 8,
        qr_size + 8,
        4,
        fill=1,
        stroke=1,
    )

    pdf.drawImage(
        ImageReader(qr_buffer),
        qr_x,
        qr_y,
        width=qr_size,
        height=qr_size,
        preserveAspectRatio=True,
        mask="auto",
    )

    center_text(
        pdf,
        "SCAN TO VERIFY",
        PAGE_WIDTH / 2,
        Y(478),
        "Helvetica-Bold",
        6,
        NAVY,
    )

    center_text(
        pdf,
        f"AUTH REF: {auth_reference}",
        PAGE_WIDTH / 2,
        Y(490),
        "Helvetica",
        6,
        GREY,
    )

    # --------------------------------------------------------
    # AUTHORIZED SIGNATURE
    # --------------------------------------------------------

    signature_x = PAGE_WIDTH - 190

    line(
        pdf,
        signature_x,
        454,
        PAGE_WIDTH - 55,
        454,
        NAVY,
        1.2,
    )

    center_text(
        pdf,
        "Authorized Signature",
        signature_x + 67,
        Y(468),
        "Times-Italic",
        10,
        NAVY,
    )

    # --------------------------------------------------------
    # FINALIZE ONE-PAGE PDF
    # --------------------------------------------------------

    pdf.showPage()
    pdf.save()

    brand_buffer.close()
    mascot_buffer.close()
    qr_buffer.close()

    return output.getvalue()
