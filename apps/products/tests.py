
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from rest_framework import status
from rest_framework.test import APITestCase

from apps.students.models import StudentProfile
from apps.products.models import (
    ProductCategory,
    StudentProduct,
    RevenueShareRule,
    ProductSale,
)
from apps.products.services import (
    ProductServiceError,
    create_student_product,
    submit_student_product,
    review_student_product,
    publish_student_product,
    archive_student_product,
    get_published_products,
    get_student_products,
    get_active_revenue_share_rule,
    create_product_sale,
    confirm_product_sale,
    cancel_product_sale,
    refund_product_sale,
)

User = get_user_model()


class ProductTestDataMixin:

    def create_user(self, username, role="STUDENT", is_staff=False):
        return User.objects.create_user(
            username=username,
            email=f"{username}@example.com",
            password="TestPassword123!",
            role=role,
            is_staff=is_staff,
        )

    def create_student(self, username):
        user = self.create_user(username)

        profile = StudentProfile.objects.create(
            user=user,
            registration_number=f"BRL-{username.upper()}",
            school_name="Test School",
            class_level="Primary 5",
            competition_category="PRIMARY_SENIOR",
            country="Nigeria",
        )

        return user, profile

    def create_category(self, name="Books", active=True):
        return ProductCategory.objects.create(
            name=name,
            is_active=active,
        )

    def create_product(self, student, category, **kwargs):
        defaults = {
            "title": "Test Product",
            "description": "A product for testing.",
            "price": Decimal("1000.00"),
            "currency": "NGN",
            "image_url": "https://example.com/product.jpg",
            "status": StudentProduct.Status.DRAFT,
        }
        defaults.update(kwargs)

        return StudentProduct.objects.create(
            student=student,
            category=category,
            **defaults,
        )

    def create_admin(self):
        return self.create_user(
            "product_admin",
            role="ADMIN",
        )

    def create_revenue_rule(self, student="70.00", platform="30.00"):
        return RevenueShareRule.objects.create(
            name=f"Rule {RevenueShareRule.objects.count() + 1}",
            student_percentage=Decimal(student),
            platform_percentage=Decimal(platform),
            is_active=True,
        )


class ProductServiceTests(ProductTestDataMixin, TestCase):

    def setUp(self):
        self.student_user, self.student = self.create_student("student_one")
        self.other_user, self.other_student = self.create_student("student_two")
        self.admin = self.create_admin()
        self.category = self.create_category()

    def test_student_can_create_draft_product(self):
        product = create_student_product(
            student_user=self.student_user,
            category_id=self.category.id,
            title="  My Book  ",
            description="  My description  ",
            price="1250.50",
        )

        self.assertEqual(product.student, self.student)
        self.assertEqual(product.title, "My Book")
        self.assertEqual(product.description, "My description")
        self.assertEqual(product.price, Decimal("1250.50"))
        self.assertEqual(product.status, StudentProduct.Status.DRAFT)

    def test_product_price_is_rounded_to_two_decimal_places(self):
        product = create_student_product(
            student_user=self.student_user,
            category_id=self.category.id,
            title="Rounded Product",
            description="Description",
            price="10.555",
        )

        self.assertEqual(product.price, Decimal("10.56"))

    def test_student_cannot_create_product_without_profile(self):
        user = self.create_user("no_profile")

        with self.assertRaises(ProductServiceError):
            create_student_product(
                user,
                self.category.id,
                "Product",
                "Description",
                "100",
            )

    def test_blank_product_title_is_rejected(self):
        with self.assertRaises(ProductServiceError):
            create_student_product(
                self.student_user,
                self.category.id,
                " ",
                "Description",
                "100",
            )

    def test_blank_product_description_is_rejected(self):
        with self.assertRaises(ProductServiceError):
            create_student_product(
                self.student_user,
                self.category.id,
                "Product",
                " ",
                "100",
            )

    def test_inactive_category_cannot_be_used(self):
        category = self.create_category("Inactive", active=False)

        with self.assertRaises(ProductServiceError):
            create_student_product(
                self.student_user,
                category.id,
                "Product",
                "Description",
                "100",
            )

    def test_negative_product_price_is_rejected(self):
        with self.assertRaises(ProductServiceError):
            create_student_product(
                self.student_user,
                self.category.id,
                "Product",
                "Description",
                "-10",
            )

    def test_invalid_currency_is_rejected(self):
        with self.assertRaises(ProductServiceError):
            create_student_product(
                self.student_user,
                self.category.id,
                "Product",
                "Description",
                "100",
                currency="US",
            )

    def test_student_can_submit_product_with_image(self):
        product = self.create_product(self.student, self.category)

        submitted = submit_student_product(
            product.id,
            self.student_user,
        )

        self.assertEqual(
            submitted.status,
            StudentProduct.Status.SUBMITTED,
        )
        self.assertIsNotNone(submitted.submitted_at)

    def test_product_without_image_cannot_be_submitted(self):
        product = self.create_product(
            self.student,
            self.category,
            image_url="",
        )

        with self.assertRaises(ProductServiceError):
            submit_student_product(product.id, self.student_user)

    def test_student_cannot_submit_another_students_product(self):
        product = self.create_product(self.student, self.category)

        with self.assertRaises(ProductServiceError):
            submit_student_product(product.id, self.other_user)

    def test_product_cannot_be_submitted_twice(self):
        product = self.create_product(self.student, self.category)

        submit_student_product(product.id, self.student_user)

        with self.assertRaises(ProductServiceError):
            submit_student_product(product.id, self.student_user)

    def test_administrator_can_approve_submitted_product(self):
        product = self.create_product(self.student, self.category)
        submit_student_product(product.id, self.student_user)

        reviewed = review_student_product(
            product.id,
            self.admin,
            "APPROVED",
            "Approved for publication.",
        )

        self.assertEqual(
            reviewed.status,
            StudentProduct.Status.APPROVED,
        )
        self.assertEqual(reviewed.reviewed_by, self.admin)
        self.assertIsNotNone(reviewed.approved_at)

    def test_administrator_can_reject_submitted_product(self):
        product = self.create_product(self.student, self.category)
        submit_student_product(product.id, self.student_user)

        reviewed = review_student_product(
            product.id,
            self.admin,
            "REJECTED",
            "Please improve the product.",
        )

        self.assertEqual(
            reviewed.status,
            StudentProduct.Status.REJECTED,
        )
        self.assertEqual(
            reviewed.reviewer_feedback,
            "Please improve the product.",
        )

    def test_non_administrator_cannot_review_product(self):
        product = self.create_product(self.student, self.category)
        submit_student_product(product.id, self.student_user)

        with self.assertRaises(ProductServiceError):
            review_student_product(
                product.id,
                self.student_user,
                "APPROVED",
            )

    def test_invalid_review_decision_is_rejected(self):
        product = self.create_product(self.student, self.category)
        submit_student_product(product.id, self.student_user)

        with self.assertRaises(ProductServiceError):
            review_student_product(
                product.id,
                self.admin,
                "PUBLISHED",
            )

    def test_product_must_be_approved_before_publishing(self):
        product = self.create_product(self.student, self.category)

        with self.assertRaises(ProductServiceError):
            publish_student_product(product.id, self.admin)

    def test_administrator_can_publish_approved_product(self):
        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.APPROVED,
        )

        published = publish_student_product(product.id, self.admin)

        self.assertEqual(
            published.status,
            StudentProduct.Status.PUBLISHED,
        )
        self.assertIsNotNone(published.published_at)

    def test_non_administrator_cannot_publish_product(self):
        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.APPROVED,
        )

        with self.assertRaises(ProductServiceError):
            publish_student_product(product.id, self.student_user)

    def test_administrator_can_archive_published_product(self):
        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
        )

        archived = archive_student_product(product.id, self.admin)

        self.assertEqual(
            archived.status,
            StudentProduct.Status.ARCHIVED,
        )

    def test_only_published_products_are_public(self):
        published = self.create_product(
            self.student,
            self.category,
            title="Published",
            status=StudentProduct.Status.PUBLISHED,
        )

        self.create_product(
            self.student,
            self.category,
            title="Draft",
        )

        results = list(get_published_products())

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].id, published.id)

    def test_student_sees_only_own_products(self):
        own_product = self.create_product(self.student, self.category)
        self.create_product(self.other_student, self.category)

        results = list(get_student_products(self.student_user))

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].id, own_product.id)

    def test_active_revenue_rule_is_returned(self):
        rule = self.create_revenue_rule()

        result = get_active_revenue_share_rule()

        self.assertEqual(result.id, rule.id)

    def test_expired_revenue_rule_is_not_selected(self):
        RevenueShareRule.objects.create(
            name="Expired Rule",
            student_percentage=Decimal("70.00"),
            platform_percentage=Decimal("30.00"),
            is_active=True,
            effective_until=timezone.localdate() - timedelta(days=1),
        )

        with self.assertRaises(ProductServiceError):
            get_active_revenue_share_rule()

    def test_revenue_percentages_must_total_one_hundred(self):
        self.create_revenue_rule("70.00", "20.00")

        with self.assertRaises(ProductServiceError):
            get_active_revenue_share_rule()

    def test_sale_calculates_revenue_shares_correctly(self):
        self.create_revenue_rule()

        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
            price=Decimal("1000.00"),
        )

        sale = create_product_sale(
            product.id,
            quantity=2,
            external_reference="PAYMENT-001",
        )

        self.assertEqual(sale.total_amount, Decimal("2000.00"))
        self.assertEqual(sale.student_amount, Decimal("1400.00"))
        self.assertEqual(sale.platform_amount, Decimal("600.00"))
        self.assertEqual(sale.status, ProductSale.Status.PENDING)

    def test_sale_quantity_must_be_positive(self):
        self.create_revenue_rule()

        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
        )

        with self.assertRaises(ProductServiceError):
            create_product_sale(product.id, quantity=0)

    def test_unpublished_product_cannot_be_sold(self):
        self.create_revenue_rule()

        product = self.create_product(self.student, self.category)

        with self.assertRaises(ProductServiceError):
            create_product_sale(product.id)

    def test_zero_price_product_cannot_create_paid_sale(self):
        self.create_revenue_rule()

        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
            price=Decimal("0.00"),
        )

        with self.assertRaises(ProductServiceError):
            create_product_sale(product.id)

    def test_duplicate_external_payment_reference_is_rejected(self):
        self.create_revenue_rule()

        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
        )

        create_product_sale(
            product.id,
            external_reference="PAYMENT-DUPLICATE",
        )

        with self.assertRaises(ProductServiceError):
            create_product_sale(
                product.id,
                external_reference="PAYMENT-DUPLICATE",
            )

    def test_administrator_can_confirm_pending_sale(self):
        self.create_revenue_rule()

        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
        )

        sale = create_product_sale(product.id)

        confirmed = confirm_product_sale(sale.id, self.admin)

        self.assertEqual(
            confirmed.status,
            ProductSale.Status.CONFIRMED,
        )
        self.assertIsNotNone(confirmed.sold_at)

    def test_non_administrator_cannot_confirm_sale(self):
        self.create_revenue_rule()

        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
        )

        sale = create_product_sale(product.id)

        with self.assertRaises(ProductServiceError):
            confirm_product_sale(sale.id, self.student_user)

    def test_administrator_can_cancel_pending_sale(self):
        self.create_revenue_rule()

        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
        )

        sale = create_product_sale(product.id)

        cancelled = cancel_product_sale(sale.id, self.admin)

        self.assertEqual(
            cancelled.status,
            ProductSale.Status.CANCELLED,
        )

    def test_confirmed_sale_can_be_refunded(self):
        self.create_revenue_rule()

        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
        )

        sale = create_product_sale(product.id)
        confirm_product_sale(sale.id, self.admin)

        refunded = refund_product_sale(sale.id, self.admin)

        self.assertEqual(
            refunded.status,
            ProductSale.Status.REFUNDED,
        )

    def test_pending_sale_cannot_be_refunded(self):
        self.create_revenue_rule()

        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
        )

        sale = create_product_sale(product.id)

        with self.assertRaises(ProductServiceError):
            refund_product_sale(sale.id, self.admin)


class ProductAPITests(ProductTestDataMixin, APITestCase):

    def setUp(self):
        self.student_user, self.student = self.create_student("api_student")
        self.other_user, self.other_student = self.create_student("api_other")
        self.admin = self.create_user("api_admin", role="ADMIN")

        self.category = self.create_category()

        self.products_url = "/api/v1/products/"

    def test_unauthenticated_user_cannot_access_student_products(self):
        response = self.client.get(self.products_url)

        self.assertIn(
            response.status_code,
            [
                status.HTTP_401_UNAUTHORIZED,
                status.HTTP_403_FORBIDDEN,
            ],
        )

    def test_student_can_create_product_through_api(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.post(
            self.products_url,
            {
                "category": self.category.id,
                "title": "API Product",
                "description": "API description",
                "price": "500.00",
                "currency": "NGN",
            },
            format="json",
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED,
        )
        self.assertTrue(
            StudentProduct.objects.filter(
                student=self.student,
                title="API Product",
            ).exists()
        )

    def test_student_can_only_list_own_products_through_api(self):
        self.create_product(self.student, self.category)
        self.create_product(self.other_student, self.category)

        self.client.force_authenticate(user=self.student_user)

        response = self.client.get(self.products_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        results = (
            response.data["results"]
            if isinstance(response.data, dict)
            else response.data
        )

        self.assertEqual(len(results), 1)

    def test_student_cannot_access_administrator_product_list(self):
        self.client.force_authenticate(user=self.student_user)

        response = self.client.get(
            "/api/v1/products/admin/products/"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_public_marketplace_displays_published_products(self):
        product = self.create_product(
            self.student,
            self.category,
            status=StudentProduct.Status.PUBLISHED,
        )

        response = self.client.get(
            "/api/v1/products/marketplace/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        results = (
            response.data["results"]
            if isinstance(response.data, dict)
            else response.data
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["id"], product.id)

    def test_young_creators_leaderboard_ranks_and_awards_medals(self):
        self.create_revenue_rule()

        creators = []
        for username in ("leader_one", "leader_two", "leader_three"):
            user, profile = self.create_student(username)
            user.first_name = username.replace("_", " ").title()
            user.save()
            creators.append((user, profile))

        def add_sale(profile, user, confirm=True, cancel=False, refund=False):
            product = self.create_product(
                profile,
                self.category,
                status=StudentProduct.Status.PUBLISHED,
                title=f"Product by {user.username}",
            )
            sale = create_product_sale(product.id)

            if confirm or refund:
                sale = confirm_product_sale(sale.id, self.admin)

            if refund:
                refund_product_sale(sale.id, self.admin)
            elif cancel:
                cancel_product_sale(sale.id, self.admin)

            return sale

        # First and second creators tie for gold.
        for _ in range(2):
            add_sale(creators[0][1], creators[0][0])
            add_sale(creators[1][1], creators[1][0])

        # Third creator has one confirmed sale and several excluded sales.
        add_sale(creators[2][1], creators[2][0])
        add_sale(creators[2][1], creators[2][0], confirm=False)
        add_sale(creators[2][1], creators[2][0], confirm=False, cancel=True)
        add_sale(creators[2][1], creators[2][0], refund=True)

        response = self.client.get(
            "/api/v1/products/leaderboard/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        results = response.data
        self.assertEqual(len(results), 3)

        self.assertEqual(results[0]["rank"], 1)
        self.assertEqual(results[0]["medal"], "Gold")
        self.assertEqual(results[0]["medal_emoji"], "??")
        self.assertEqual(results[0]["confirmed_sales"], 2)

        self.assertEqual(results[1]["rank"], 1)
        self.assertEqual(results[1]["medal"], "Gold")
        self.assertEqual(results[1]["confirmed_sales"], 2)

        self.assertEqual(results[2]["rank"], 3)
        self.assertEqual(results[2]["medal"], "Bronze")
        self.assertEqual(results[2]["medal_emoji"], "??")
        self.assertEqual(results[2]["confirmed_sales"], 1)

    def test_young_creators_leaderboard_is_public(self):
        response = self.client.get(
            "/api/v1/products/leaderboard/"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, [])
