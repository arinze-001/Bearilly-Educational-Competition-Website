
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.students.models import StudentProfile
from apps.products.models import (
    ProductCategory,
    StudentProduct,
    RevenueShareRule,
    ProductSale,
)


class ProductServiceError(Exception):
    """Raised when a product operation fails."""


CENT = Decimal("0.01")


def is_product_administrator(user):
    return bool(
        user
        and user.is_authenticated
        and (
            user.is_staff
            or user.is_superuser
            or getattr(user, "role", None) in ["ADMIN", "STAFF"]
        )
    )


def require_product_administrator(user):
    if not is_product_administrator(user):
        raise ProductServiceError(
            "Administrator permission is required."
        )


def get_student_profile(user):
    try:
        return StudentProfile.objects.get(user=user)
    except StudentProfile.DoesNotExist:
        raise ProductServiceError(
            "Student profile does not exist."
        )


def money(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ProductServiceError("Invalid monetary amount.")

    if not amount.is_finite():
        raise ProductServiceError("Invalid monetary amount.")

    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


@transaction.atomic
def create_student_product(
    student_user,
    category_id,
    title,
    description,
    price,
    currency="NGN",
    image_url="",
    product_file=None,
    purchase_url="",
    parfuntish_support_url="",
    gift_url="",
):
    """Create a student product in draft status."""

    student = get_student_profile(student_user)

    if not title or not title.strip():
        raise ProductServiceError("Product title is required.")

    if not description or not description.strip():
        raise ProductServiceError("Product description is required.")

    try:
        category = ProductCategory.objects.get(
            pk=category_id,
            is_active=True,
        )
    except ProductCategory.DoesNotExist:
        raise ProductServiceError(
            "Product category does not exist or is inactive."
        )

    price = money(price)

    if price < 0:
        raise ProductServiceError(
            "Product price cannot be negative."
        )

    currency = (currency or "NGN").upper().strip()

    if len(currency) != 3:
        raise ProductServiceError(
            "Currency must be a three-letter currency code."
        )

    return StudentProduct.objects.create(
        student=student,
        category=category,
        title=title.strip(),
        description=description.strip(),
        price=price,
        currency=currency,
        image_url=image_url,
        product_file=product_file,
        purchase_url=purchase_url,
        parfuntish_support_url=parfuntish_support_url,
        gift_url=gift_url,
        status=StudentProduct.Status.DRAFT,
    )


@transaction.atomic
def submit_student_product(product_id, student_user):
    """Submit a student's draft product for moderation."""

    student = get_student_profile(student_user)

    try:
        product = StudentProduct.objects.select_for_update().get(
            pk=product_id,
            student=student,
        )
    except StudentProduct.DoesNotExist:
        raise ProductServiceError(
            "Product does not exist or does not belong to you."
        )

    if product.status != StudentProduct.Status.DRAFT:
        raise ProductServiceError(
            "Only draft products can be submitted."
        )

    if not product.title.strip() or not product.description.strip():
        raise ProductServiceError(
            "Product title and description are required."
        )

    if product.price < 0:
        raise ProductServiceError("Invalid product price.")

    if not product.image_url and not product.product_file:
        raise ProductServiceError(
            "Provide a product image URL or product file."
        )

    if not product.category.is_active:
        raise ProductServiceError(
            "This product category is inactive."
        )

    product.status = StudentProduct.Status.SUBMITTED
    product.submitted_at = timezone.now()

    product.save(
        update_fields=[
            "status",
            "submitted_at",
            "updated_at",
        ]
    )

    return product


@transaction.atomic
def review_student_product(
    product_id,
    reviewer,
    decision,
    feedback="",
):
    """Approve or reject a submitted product."""

    require_product_administrator(reviewer)

    decision = str(decision).upper()

    allowed_decisions = [
        StudentProduct.Status.APPROVED,
        StudentProduct.Status.REJECTED,
    ]

    if decision not in allowed_decisions:
        raise ProductServiceError(
            "Review decision must be APPROVED or REJECTED."
        )

    try:
        product = StudentProduct.objects.select_for_update().get(
            pk=product_id
        )
    except StudentProduct.DoesNotExist:
        raise ProductServiceError("Product does not exist.")

    if product.status not in [
        StudentProduct.Status.SUBMITTED,
        StudentProduct.Status.UNDER_REVIEW,
    ]:
        raise ProductServiceError(
            "This product is not awaiting moderation."
        )

    product.status = decision
    product.reviewed_by = reviewer
    product.reviewer_feedback = feedback

    if decision == StudentProduct.Status.APPROVED:
        product.approved_at = timezone.now()

    product.save(
        update_fields=[
            "status",
            "reviewed_by",
            "reviewer_feedback",
            "approved_at",
            "updated_at",
        ]
    )

    return product


@transaction.atomic
def publish_student_product(product_id, administrator):
    """Publish an approved student product."""

    require_product_administrator(administrator)

    try:
        product = StudentProduct.objects.select_for_update().get(
            pk=product_id
        )
    except StudentProduct.DoesNotExist:
        raise ProductServiceError("Product does not exist.")

    if product.status != StudentProduct.Status.APPROVED:
        raise ProductServiceError(
            "Only approved products can be published."
        )

    if not product.category.is_active:
        raise ProductServiceError(
            "Cannot publish a product in an inactive category."
        )

    product.status = StudentProduct.Status.PUBLISHED
    product.published_at = timezone.now()

    product.save(
        update_fields=[
            "status",
            "published_at",
            "updated_at",
        ]
    )

    return product


@transaction.atomic
def archive_student_product(product_id, administrator):
    """Archive a published product."""

    require_product_administrator(administrator)

    try:
        product = StudentProduct.objects.select_for_update().get(
            pk=product_id
        )
    except StudentProduct.DoesNotExist:
        raise ProductServiceError("Product does not exist.")

    if product.status != StudentProduct.Status.PUBLISHED:
        raise ProductServiceError(
            "Only published products can be archived."
        )

    product.status = StudentProduct.Status.ARCHIVED
    product.save(update_fields=["status", "updated_at"])

    return product


def get_published_products(category_id=None):
    """Return products publicly available in the marketplace."""

    products = StudentProduct.objects.filter(
        status=StudentProduct.Status.PUBLISHED,
        category__is_active=True,
    ).select_related(
        "student",
        "category",
    )

    if category_id is not None:
        products = products.filter(category_id=category_id)

    return products.order_by("-published_at")


def get_student_products(student_user):
    """Return the authenticated student's own products."""

    student = get_student_profile(student_user)

    return StudentProduct.objects.filter(
        student=student
    ).select_related(
        "category",
        "reviewed_by",
    ).order_by("-created_at")


def get_administrator_products(administrator, product_status=None):
    """Return products for administrator moderation."""

    require_product_administrator(administrator)

    products = StudentProduct.objects.all().select_related(
        "student",
        "category",
        "reviewed_by",
    )

    if product_status:
        if product_status not in StudentProduct.Status.values:
            raise ProductServiceError(
                "Invalid product status."
            )

        products = products.filter(status=product_status)

    return products.order_by("-created_at")


def get_active_revenue_share_rule():
    """Find the active revenue-sharing rule for today's date."""

    today = timezone.localdate()

    rules = RevenueShareRule.objects.filter(
        is_active=True,
    ).filter(
        Q(effective_from__isnull=True)
        | Q(effective_from__lte=today)
    ).filter(
        Q(effective_until__isnull=True)
        | Q(effective_until__gte=today)
    ).order_by("-effective_from", "-created_at")

    rule = rules.first()

    if rule is None:
        raise ProductServiceError(
            "No active revenue-sharing rule is configured."
        )

    student_percentage = rule.student_percentage
    platform_percentage = rule.platform_percentage

    if student_percentage + platform_percentage != Decimal("100.00"):
        raise ProductServiceError(
            "Revenue-sharing percentages must total exactly 100%."
        )

    return rule


@transaction.atomic
def create_product_sale(
    product_id,
    quantity=1,
    external_reference="",
):
    """
    Record a pending product sale.

    This function records a sale but does not verify or collect payment.
    """

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        raise ProductServiceError("Invalid sale quantity.")

    if quantity < 1:
        raise ProductServiceError(
            "Sale quantity must be at least one."
        )

    try:
        product = StudentProduct.objects.select_for_update().get(
            pk=product_id
        )
    except StudentProduct.DoesNotExist:
        raise ProductServiceError("Product does not exist.")

    if product.status != StudentProduct.Status.PUBLISHED:
        raise ProductServiceError(
            "This product is not available for purchase."
        )

    if not product.category.is_active:
        raise ProductServiceError(
            "This product category is inactive."
        )

    if product.price <= 0:
        raise ProductServiceError(
            "A zero-priced product cannot create a paid sale."
        )

    external_reference = (external_reference or "").strip()

    if external_reference:
        existing_sale = ProductSale.objects.filter(
            external_reference=external_reference,
        ).first()

        if existing_sale:
            raise ProductServiceError(
                "This external payment reference has already been used."
            )

    rule = get_active_revenue_share_rule()

    unit_price = money(product.price)
    total_amount = money(unit_price * quantity)

    student_amount = money(
        total_amount
        * rule.student_percentage
        / Decimal("100")
    )

    # The platform receives the remainder to avoid rounding differences.
    platform_amount = money(total_amount - student_amount)

    return ProductSale.objects.create(
        product=product,
        revenue_share_rule=rule,
        external_reference=external_reference,
        quantity=quantity,
        unit_price=unit_price,
        total_amount=total_amount,
        student_amount=student_amount,
        platform_amount=platform_amount,
        currency=product.currency,
        status=ProductSale.Status.PENDING,
    )


@transaction.atomic
def confirm_product_sale(sale_id, administrator):
    """
    Confirm a pending sale after payment has been independently verified.

    A production payment provider should call an authenticated,
    verified integration that invokes this operation.
    """

    require_product_administrator(administrator)

    try:
        sale = ProductSale.objects.select_for_update().get(
            pk=sale_id
        )
    except ProductSale.DoesNotExist:
        raise ProductServiceError("Sale does not exist.")

    if sale.status != ProductSale.Status.PENDING:
        raise ProductServiceError(
            "Only pending sales can be confirmed."
        )

    sale.status = ProductSale.Status.CONFIRMED
    sale.sold_at = timezone.now()

    sale.save(
        update_fields=["status", "sold_at"]
    )

    return sale


@transaction.atomic
def cancel_product_sale(sale_id, administrator):
    """Cancel a pending sale."""

    require_product_administrator(administrator)

    try:
        sale = ProductSale.objects.select_for_update().get(
            pk=sale_id
        )
    except ProductSale.DoesNotExist:
        raise ProductServiceError("Sale does not exist.")

    if sale.status != ProductSale.Status.PENDING:
        raise ProductServiceError(
            "Only pending sales can be cancelled."
        )

    sale.status = ProductSale.Status.CANCELLED
    sale.save(update_fields=["status"])

    return sale


@transaction.atomic
def refund_product_sale(sale_id, administrator):
    """Record a refund after the payment provider confirms it."""

    require_product_administrator(administrator)

    try:
        sale = ProductSale.objects.select_for_update().get(
            pk=sale_id
        )
    except ProductSale.DoesNotExist:
        raise ProductServiceError("Sale does not exist.")

    if sale.status != ProductSale.Status.CONFIRMED:
        raise ProductServiceError(
            "Only confirmed sales can be refunded."
        )

    sale.status = ProductSale.Status.REFUNDED
    sale.save(update_fields=["status"])

    return sale


def get_product_sales(administrator, sale_status=None):
    """Return sales to authorized administrators."""

    require_product_administrator(administrator)

    sales = ProductSale.objects.select_related(
        "product",
        "product__student",
        "revenue_share_rule",
    )

    if sale_status:
        if sale_status not in ProductSale.Status.values:
            raise ProductServiceError(
                "Invalid sale status."
            )

        sales = sales.filter(status=sale_status)

    return sales
