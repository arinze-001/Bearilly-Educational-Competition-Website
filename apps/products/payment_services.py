
import logging
from decimal import Decimal, InvalidOperation
from urllib.parse import urlparse
from uuid import UUID

import requests

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.products.models import (
    PaymentTransaction,
    ProductSale,
    StudentProduct,
)
from apps.products.services import (
    ProductServiceError,
    get_active_revenue_share_rule,
    money,
)


logger = logging.getLogger(__name__)

FLUTTERWAVE_PROVIDER = "FLUTTERWAVE"
FLUTTERWAVE_CHECKOUT_HOSTS = {
    "checkout.flutterwave.com",
}


class PaymentServiceError(Exception):
    """Raised when a marketplace payment operation fails."""


def _flutterwave_headers():
    secret_key = settings.FLUTTERWAVE_SECRET_KEY

    if not secret_key:
        raise PaymentServiceError(
            "Flutterwave credentials are not configured."
        )

    return {
        "Authorization": f"Bearer {secret_key}",
        "Content-Type": "application/json",
    }


def _validate_checkout_currency(currency):
    currency = str(currency or "").strip().upper()

    if currency not in settings.FLUTTERWAVE_ALLOWED_CURRENCIES:
        raise PaymentServiceError(
            "This checkout currency is not currently supported."
        )

    return currency


def _validate_idempotency_key(value):
    try:
        return UUID(str(value))
    except (TypeError, ValueError, AttributeError):
        raise PaymentServiceError(
            "A valid UUID idempotency key is required."
        )


def _validate_checkout_url(value):
    if not isinstance(value, str):
        raise PaymentServiceError(
            "The payment provider returned an invalid checkout URL."
        )

    parsed = urlparse(value)

    if (
        parsed.scheme != "https"
        or parsed.hostname not in FLUTTERWAVE_CHECKOUT_HOSTS
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in (None, 443)
    ):
        raise PaymentServiceError(
            "The payment provider returned an untrusted checkout URL."
        )

    return value


def _provider_money(value, field_name):
    try:
        if value is None:
            return None

        amount = Decimal(str(value))

        if not amount.is_finite() or amount < 0:
            raise InvalidOperation

        return money(amount)

    except (InvalidOperation, TypeError, ValueError, ProductServiceError):
        raise PaymentServiceError(
            f"Flutterwave returned an invalid {field_name}."
        )


def _create_checkout_payload(payment, buyer):
    return {
        "tx_ref": str(payment.reference),
        "amount": str(payment.checkout_amount),
        "currency": payment.checkout_currency,
        "redirect_url": settings.FLUTTERWAVE_REDIRECT_URL,
        "customer": {
            "email": buyer.email,
            "name": buyer.get_full_name() or buyer.username,
            "phonenumber": buyer.phone_number or "",
        },
        "customizations": {
            "title": "BEARILLY Young Creators Studio",
            "description": f"Purchase: {payment.sale.product.title}",
        },
        "meta": {
            "payment_reference": str(payment.reference),
            "sale_id": payment.sale_id,
        },
    }


def _mark_checkout_failed(payment_id, sale_id, reason):
    with transaction.atomic():
        payment = PaymentTransaction.objects.select_for_update().get(
            pk=payment_id
        )

        if payment.status == PaymentTransaction.Status.SUCCESSFUL:
            return

        payment.status = PaymentTransaction.Status.FAILED
        payment.failure_reason = reason
        payment.save(
            update_fields=[
                "status",
                "failure_reason",
                "updated_at",
            ]
        )

        ProductSale.objects.filter(
            pk=sale_id,
            status=ProductSale.Status.PENDING,
        ).update(status=ProductSale.Status.CANCELLED)


def initialize_product_checkout(
    buyer,
    product_id,
    quantity=1,
    checkout_currency="NGN",
    idempotency_key=None,
):
    """Create a pending sale and initialize Flutterwave hosted checkout."""

    if not buyer or not buyer.is_authenticated:
        raise PaymentServiceError("Authentication is required.")

    if not buyer.is_email_verified:
        raise PaymentServiceError(
            "Verify your email address before making a purchase."
        )

    try:
        quantity = int(quantity)
    except (TypeError, ValueError):
        raise PaymentServiceError("Invalid purchase quantity.")

    if quantity < 1 or quantity > 20:
        raise PaymentServiceError(
            "Purchase quantity must be between 1 and 20."
        )

    currency = _validate_checkout_currency(checkout_currency)
    key = _validate_idempotency_key(idempotency_key)

    existing = PaymentTransaction.objects.filter(
        idempotency_key=key
    ).first()

    if existing:
        if existing.buyer_id != buyer.id:
            raise PaymentServiceError(
                "This idempotency key belongs to another buyer."
            )

        if (
            existing.sale.product_id != product_id
            or existing.sale.quantity != quantity
            or existing.checkout_currency != currency
        ):
            raise PaymentServiceError(
                "This idempotency key was already used for a different checkout."
            )

        if existing.checkout_url:
            return existing

        raise PaymentServiceError(
            "This checkout request has already been processed. "
            "Please start a new checkout request."
        )

    try:
        with transaction.atomic():
            product = (
                StudentProduct.objects
                .select_for_update()
                .select_related("category", "student")
                .get(pk=product_id)
            )

            if product.status != StudentProduct.Status.PUBLISHED:
                raise PaymentServiceError(
                    "This product is not available for purchase."
                )

            if not product.category.is_active:
                raise PaymentServiceError(
                    "This product category is inactive."
                )

            if product.price <= Decimal("0.00"):
                raise PaymentServiceError(
                    "A zero-priced product cannot use paid checkout."
                )

            if currency != product.currency.upper():
                raise PaymentServiceError(
                    "Currency conversion is not yet enabled for this purchase."
                )

            try:
                rule = get_active_revenue_share_rule()
            except ProductServiceError as error:
                raise PaymentServiceError(str(error)) from error

            unit_price = money(product.price)
            total_amount = money(unit_price * quantity)

            student_amount = money(
                total_amount
                * rule.student_percentage
                / Decimal("100")
            )

            platform_amount = money(total_amount - student_amount)

            sale = ProductSale.objects.create(
                product=product,
                revenue_share_rule=rule,
                buyer=buyer,
                quantity=quantity,
                unit_price=unit_price,
                total_amount=total_amount,
                student_amount=student_amount,
                platform_amount=platform_amount,
                currency=product.currency,
                status=ProductSale.Status.PENDING,
            )

            payment = PaymentTransaction.objects.create(
                idempotency_key=key,
                provider=FLUTTERWAVE_PROVIDER,
                sale=sale,
                buyer=buyer,
                original_amount=total_amount,
                original_currency=product.currency,
                checkout_amount=total_amount,
                checkout_currency=currency,
                exchange_rate=Decimal("1.0000000000"),
            )

    except IntegrityError as error:
        existing = PaymentTransaction.objects.filter(
            idempotency_key=key
        ).first()

        if existing and existing.buyer_id == buyer.id:
            if existing.checkout_url:
                return existing

        raise PaymentServiceError(
            "This checkout request has already been processed."
        ) from error

    payload = _create_checkout_payload(payment, buyer)

    try:
        response = requests.post(
            f"{settings.FLUTTERWAVE_BASE_URL}/payments",
            json=payload,
            headers=_flutterwave_headers(),
            timeout=settings.FLUTTERWAVE_REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()

    except (
        requests.RequestException,
        ValueError,
        PaymentServiceError,
    ) as error:
        logger.exception("Flutterwave checkout initialization failed.")

        _mark_checkout_failed(
            payment.pk,
            sale.pk,
            "Flutterwave checkout initialization failed.",
        )

        raise PaymentServiceError(
            "Payment checkout could not be initialized. Please try again."
        ) from error

    if (
        not isinstance(result, dict)
        or result.get("status") != "success"
        or not isinstance(result.get("data"), dict)
    ):
        _mark_checkout_failed(
            payment.pk,
            sale.pk,
            "Flutterwave did not return a valid checkout link.",
        )

        raise PaymentServiceError(
            "The payment provider did not create a checkout session."
        )

    try:
        checkout_url = _validate_checkout_url(
            result["data"].get("link")
        )
    except PaymentServiceError:
        _mark_checkout_failed(
            payment.pk,
            sale.pk,
            "Flutterwave returned an untrusted checkout URL.",
        )
        raise

    with transaction.atomic():
        payment = PaymentTransaction.objects.select_for_update().get(
            pk=payment.pk
        )

        if payment.status == PaymentTransaction.Status.SUCCESSFUL:
            return payment

        payment.checkout_url = checkout_url
        payment.status = PaymentTransaction.Status.PENDING
        payment.save(
            update_fields=[
                "checkout_url",
                "status",
                "updated_at",
            ]
        )

    return payment


def get_buyer_payment(reference, buyer):
    try:
        return PaymentTransaction.objects.select_related(
            "sale",
            "sale__product",
        ).get(
            reference=reference,
            buyer=buyer,
        )
    except PaymentTransaction.DoesNotExist:
        raise PaymentServiceError(
            "Payment transaction does not exist."
        )


def verify_flutterwave_transaction(payment, provider_transaction_id):
    """Verify payment directly against Flutterwave."""

    transaction_id = str(provider_transaction_id or "").strip()

    if not transaction_id or not transaction_id.isdigit():
        raise PaymentServiceError(
            "A valid Flutterwave transaction ID is required."
        )

    try:
        response = requests.get(
            (
                f"{settings.FLUTTERWAVE_BASE_URL}"
                f"/transactions/{transaction_id}/verify"
            ),
            headers=_flutterwave_headers(),
            timeout=settings.FLUTTERWAVE_REQUEST_TIMEOUT,
        )
        response.raise_for_status()
        result = response.json()

    except (requests.RequestException, ValueError) as error:
        logger.exception("Flutterwave transaction verification failed.")
        raise PaymentServiceError(
            "Payment verification is temporarily unavailable."
        ) from error

    if (
        not isinstance(result, dict)
        or result.get("status") != "success"
        or not isinstance(result.get("data"), dict)
    ):
        raise PaymentServiceError(
            "Flutterwave could not verify this transaction."
        )

    data = result["data"]

    if str(data.get("id")) != transaction_id:
        raise PaymentServiceError(
            "Provider transaction ID does not match."
        )

    if data.get("status") != "successful":
        raise PaymentServiceError(
            "The provider has not confirmed a successful payment."
        )

    if str(data.get("tx_ref")) != str(payment.reference):
        raise PaymentServiceError(
            "Payment reference does not match."
        )

    if str(data.get("currency", "")).upper() != (
        payment.checkout_currency
    ):
        raise PaymentServiceError(
            "Payment currency does not match."
        )

    charged_amount = _provider_money(
        data.get("amount"),
        "transaction amount",
    )

    if charged_amount is None or charged_amount < payment.checkout_amount:
        raise PaymentServiceError(
            "The verified payment amount is insufficient."
        )

    return data


def complete_verified_payment(payment_reference, provider_transaction_id):
    """Verify with Flutterwave, then atomically confirm the sale."""

    try:
        payment_snapshot = PaymentTransaction.objects.select_related(
            "sale"
        ).get(reference=payment_reference)
    except PaymentTransaction.DoesNotExist:
        raise PaymentServiceError(
            "Payment transaction does not exist."
        )

    provider_transaction_id = str(provider_transaction_id).strip()

    if (
        payment_snapshot.status == PaymentTransaction.Status.SUCCESSFUL
    ):
        if (
            payment_snapshot.provider_transaction_id
            == provider_transaction_id
        ):
            return payment_snapshot

        raise PaymentServiceError(
            "This payment has already been completed."
        )

    if payment_snapshot.status not in [
        PaymentTransaction.Status.PENDING,
        PaymentTransaction.Status.INITIALIZED,
    ]:
        raise PaymentServiceError(
            "This payment cannot be completed in its current state."
        )

    data = verify_flutterwave_transaction(
        payment_snapshot,
        provider_transaction_id,
    )

    provider_fee = _provider_money(
        data.get("app_fee"),
        "provider fee",
    )
    settlement_amount = _provider_money(
        data.get("amount_settled"),
        "settlement amount",
    )

    with transaction.atomic():
        try:
            payment = (
                PaymentTransaction.objects
                .select_for_update()
                .get(reference=payment_reference)
            )
        except PaymentTransaction.DoesNotExist:
            raise PaymentServiceError(
                "Payment transaction does not exist."
            )

        if payment.status == PaymentTransaction.Status.SUCCESSFUL:
            if (
                payment.provider_transaction_id
                == provider_transaction_id
            ):
                return payment

            raise PaymentServiceError(
                "This payment has already been completed."
            )

        if payment.status not in [
            PaymentTransaction.Status.PENDING,
            PaymentTransaction.Status.INITIALIZED,
        ]:
            raise PaymentServiceError(
                "This payment cannot be completed in its current state."
            )

        if PaymentTransaction.objects.filter(
            provider_transaction_id=provider_transaction_id
        ).exclude(pk=payment.pk).exists():
            raise PaymentServiceError(
                "This provider transaction has already been used."
            )

        sale = ProductSale.objects.select_for_update().get(
            pk=payment.sale_id
        )

        if sale.status != ProductSale.Status.PENDING:
            raise PaymentServiceError(
                "The associated sale is no longer pending."
            )

        now = timezone.now()

        payment.provider_transaction_id = provider_transaction_id
        payment.provider_reference = str(data.get("flw_ref", ""))
        payment.status = PaymentTransaction.Status.SUCCESSFUL
        payment.verified_at = now
        payment.paid_at = now
        payment.provider_fee = provider_fee
        payment.settlement_amount = settlement_amount
        payment.settlement_currency = str(
            data.get("currency", "")
        ).upper()

        payment.save(
            update_fields=[
                "provider_transaction_id",
                "provider_reference",
                "status",
                "verified_at",
                "paid_at",
                "provider_fee",
                "settlement_amount",
                "settlement_currency",
                "updated_at",
            ]
        )

        sale.status = ProductSale.Status.CONFIRMED
        sale.external_reference = str(payment.reference)
        sale.sold_at = now

        sale.save(
            update_fields=[
                "status",
                "external_reference",
                "sold_at",
            ]
        )

        return payment
