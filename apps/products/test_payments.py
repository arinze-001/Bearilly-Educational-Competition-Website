
from uuid import uuid4
from unittest.mock import Mock, patch

from django.test import override_settings
from django.urls import reverse

from rest_framework import status
from rest_framework.test import APITestCase

from apps.products.models import (
    PaymentTransaction,
    ProductSale,
    StudentProduct,
)

from apps.products.tests import ProductTestDataMixin


@override_settings(
    FLUTTERWAVE_MODE="sandbox",
    FLUTTERWAVE_SECRET_KEY="test-secret-key",
    FLUTTERWAVE_SECRET_HASH="test-webhook-hash",
    FLUTTERWAVE_BASE_URL="https://api.flutterwave.com/v3",
    FLUTTERWAVE_REDIRECT_URL="http://localhost:5173/payment/return",
    FLUTTERWAVE_ALLOWED_CURRENCIES=("NGN",),
    FLUTTERWAVE_REQUEST_TIMEOUT=5,
)
class ProductPaymentAPITests(ProductTestDataMixin, APITestCase):

    def setUp(self):
        self.seller_user, self.seller = self.create_student(
            "payment_seller"
        )

        self.buyer = self.create_user("payment_buyer")
        self.buyer.is_email_verified = True
        self.buyer.save(update_fields=["is_email_verified"])

        self.other_buyer = self.create_user("payment_other_buyer")
        self.other_buyer.is_email_verified = True
        self.other_buyer.save(update_fields=["is_email_verified"])

        self.category = self.create_category()

        self.product = self.create_product(
            self.seller,
            self.category,
            title="Young Creators Test Book",
            price="1000.00",
            currency="NGN",
            status=StudentProduct.Status.PUBLISHED,
        )

        self.revenue_rule = self.create_revenue_rule()

        self.checkout_url = reverse("payment-checkout")
        self.verify_url = reverse("payment-verify")
        self.webhook_url = reverse("flutterwave-webhook")

        self.client.force_authenticate(user=self.buyer)

    def checkout_payload(self, key=None):
        return {
            "product_id": self.product.id,
            "quantity": 1,
            "checkout_currency": "NGN",
            "idempotency_key": str(key or uuid4()),
        }

    def mocked_checkout_response(self):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "status": "success",
            "data": {
                "link": (
                    "https://checkout.flutterwave.com/v3/hosted/pay/test"
                )
            },
        }
        return response

    def mocked_verification_response(self, reference):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {
            "status": "success",
            "data": {
                "id": 123456,
                "tx_ref": str(reference),
                "flw_ref": "FLW-TEST-REFERENCE",
                "status": "successful",
                "currency": "NGN",
                "amount": "1000.00",
                "app_fee": "30.00",
                "amount_settled": "970.00",
            },
        }
        return response

    @patch("apps.products.payment_services.requests.post")
    def test_buyer_can_initialize_checkout(self, mock_post):
        mock_post.return_value = self.mocked_checkout_response()

        response = self.client.post(
            self.checkout_url,
            self.checkout_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertIn("reference", response.data)
        self.assertIn("checkout_url", response.data)

        payment = PaymentTransaction.objects.get(
            reference=response.data["reference"]
        )

        self.assertEqual(payment.buyer, self.buyer)
        self.assertEqual(
            payment.status,
            PaymentTransaction.Status.PENDING,
        )
        self.assertEqual(str(payment.checkout_amount), "1000.00")
        self.assertEqual(payment.checkout_currency, "NGN")

        self.assertEqual(
            payment.sale.status,
            ProductSale.Status.PENDING,
        )

        mock_post.assert_called_once()

    @patch("apps.products.payment_services.requests.post")
    def test_repeated_checkout_request_is_idempotent(self, mock_post):
        mock_post.return_value = self.mocked_checkout_response()

        key = uuid4()
        payload = self.checkout_payload(key)

        first_response = self.client.post(
            self.checkout_url,
            payload,
            format="json",
        )

        second_response = self.client.post(
            self.checkout_url,
            payload,
            format="json",
        )

        self.assertEqual(
            first_response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertEqual(
            second_response.status_code,
            status.HTTP_201_CREATED,
        )

        self.assertEqual(
            first_response.data["reference"],
            second_response.data["reference"],
        )

        self.assertEqual(
            PaymentTransaction.objects.count(),
            1,
        )

        self.assertEqual(
            ProductSale.objects.count(),
            1,
        )

        mock_post.assert_called_once()

    @patch("apps.products.payment_services.requests.post")
    def test_unverified_buyer_cannot_checkout(self, mock_post):
        self.buyer.is_email_verified = False
        self.buyer.save(update_fields=["is_email_verified"])

        response = self.client.post(
            self.checkout_url,
            self.checkout_payload(),
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            PaymentTransaction.objects.count(),
            0,
        )

        mock_post.assert_not_called()

    @patch("apps.products.payment_services.requests.post")
    def test_buyer_cannot_view_another_buyers_payment(self, mock_post):
        mock_post.return_value = self.mocked_checkout_response()

        checkout_response = self.client.post(
            self.checkout_url,
            self.checkout_payload(),
            format="json",
        )

        reference = checkout_response.data["reference"]

        self.client.force_authenticate(user=self.other_buyer)

        response = self.client.get(
            reverse(
                "payment-status",
                kwargs={"reference": reference},
            )
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST,
        )

    @patch("apps.products.payment_services.requests.post")
    @patch("apps.products.payment_services.requests.get")
    def test_verified_payment_confirms_sale(
        self,
        mock_get,
        mock_post,
    ):
        mock_post.return_value = self.mocked_checkout_response()

        checkout_response = self.client.post(
            self.checkout_url,
            self.checkout_payload(),
            format="json",
        )

        reference = checkout_response.data["reference"]

        mock_get.return_value = self.mocked_verification_response(
            reference
        )

        response = self.client.post(
            self.verify_url,
            {
                "reference": reference,
                "provider_transaction_id": "123456",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        payment = PaymentTransaction.objects.get(
            reference=reference
        )

        payment.sale.refresh_from_db()

        self.assertEqual(
            payment.status,
            PaymentTransaction.Status.SUCCESSFUL,
        )

        self.assertEqual(
            payment.sale.status,
            ProductSale.Status.CONFIRMED,
        )

        self.assertEqual(
            payment.provider_transaction_id,
            "123456",
        )

        self.assertIsNotNone(payment.verified_at)
        self.assertIsNotNone(payment.paid_at)

    def test_invalid_webhook_signature_is_rejected(self):
        response = self.client.post(
            self.webhook_url,
            {
                "event": "charge.completed",
                "data": {
                    "id": 123456,
                    "status": "successful",
                },
            },
            format="json",
            HTTP_VERIF_HASH="wrong-secret",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_401_UNAUTHORIZED,
        )

    @patch("apps.products.payment_services.requests.post")
    @patch("apps.products.payment_services.requests.get")
    def test_valid_webhook_verifies_and_confirms_payment(
        self,
        mock_get,
        mock_post,
    ):
        mock_post.return_value = self.mocked_checkout_response()

        checkout_response = self.client.post(
            self.checkout_url,
            self.checkout_payload(),
            format="json",
        )

        reference = checkout_response.data["reference"]

        mock_get.return_value = self.mocked_verification_response(
            reference
        )

        response = self.client.post(
            self.webhook_url,
            {
                "event": "charge.completed",
                "data": {
                    "id": 123456,
                    "tx_ref": reference,
                    "status": "successful",
                },
            },
            format="json",
            HTTP_VERIF_HASH="test-webhook-hash",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK,
        )

        payment = PaymentTransaction.objects.get(
            reference=reference
        )

        payment.sale.refresh_from_db()

        self.assertEqual(
            payment.status,
            PaymentTransaction.Status.SUCCESSFUL,
        )

        self.assertEqual(
            payment.sale.status,
            ProductSale.Status.CONFIRMED,
        )

        self.assertIsNotNone(payment.webhook_received_at)
