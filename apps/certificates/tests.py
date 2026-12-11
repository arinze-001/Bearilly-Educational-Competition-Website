import tempfile
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone

from rest_framework.test import APIClient

from apps.competition.models import Competition, CompetitionCategory
from apps.examinations.models import Examination, ExaminationAttempt
from apps.students.models import StudentProfile
from apps.results.models import ExaminationResult
from apps.finale.models import Certificate
from apps.certificates.services import (
    create_completion_certificate_application,
    approve_completion_certificate,
    reject_completion_certificate,
)


User = get_user_model()


class CertificateTestBase(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)

        self.media_override = override_settings(
            MEDIA_ROOT=self.media_directory.name,
            BEARILLY_PUBLIC_URL="https://bearilly.example.com",
        )
        self.media_override.enable()
        self.addCleanup(self.media_override.disable)

        self.admin = User.objects.create_user(
            username="certificate_admin",
            email="certificate_admin@example.com",
            password="TestPassword123!",
            role="ADMIN",
            is_staff=True,
        )

        self.student_user = User.objects.create_user(
            username="certificate_student",
            email="certificate_student@example.com",
            password="TestPassword123!",
            role="STUDENT",
        )

        self.other_user = User.objects.create_user(
            username="other_certificate_student",
            email="other_student@example.com",
            password="TestPassword123!",
            role="STUDENT",
        )

        self.student = StudentProfile.objects.create(
            user=self.student_user,
            registration_number="BRL-CERT-0001",
            school_name="BEARILLY Test School",
            class_level="Primary 4",
            competition_category=(
                StudentProfile.CompetitionCategory.PRIMARY_JUNIOR
            ),
            is_approved=True,
        )

        self.other_student = StudentProfile.objects.create(
            user=self.other_user,
            registration_number="BRL-CERT-0002",
            school_name="BEARILLY Test School",
            class_level="Primary 4",
            competition_category=(
                StudentProfile.CompetitionCategory.PRIMARY_JUNIOR
            ),
            is_approved=True,
        )

        self.competition = Competition.objects.create(
            name="BEARILLY Certificate Test",
            slug="bearilly-certificate-test",
        )

        self.category = CompetitionCategory.objects.create(
            competition=self.competition,
            level=CompetitionCategory.Level.PRIMARY_JUNIOR,
        )

        self.examination = Examination.objects.create(
            competition_category=self.category,
            title="Certificate Test Examination",
        )

        self.result_counter = 0

    def create_result(
        self,
        student=None,
        qualification_status=ExaminationResult.QualificationStatus.PASSED,
        graded=True,
    ):
        self.result_counter += 1
        student = student or self.student

        attempt = ExaminationAttempt.objects.create(
            examination=self.examination,
            student=student,
            deadline_at=timezone.now() + timedelta(hours=1),
        )

        return ExaminationResult.objects.create(
            attempt=attempt,
            student=student,
            competition=self.competition,
            category=self.category,
            qualification_status=qualification_status,
            percentage=Decimal("85.00"),
            graded_at=timezone.now() if graded else None,
        )

    def create_pending_certificate(self, student=None):
        result = self.create_result(student=student)
        return create_completion_certificate_application(result)


class CertificateApplicationServiceTests(CertificateTestBase):

    def test_passed_graded_result_creates_pending_application(self):
        result = self.create_result()

        certificate = create_completion_certificate_application(result)

        self.assertIsNotNone(certificate)
        self.assertEqual(certificate.student, self.student)
        self.assertEqual(
            certificate.certificate_type,
            Certificate.CertificateType.COMPLETION,
        )
        self.assertEqual(
            certificate.approval_status,
            Certificate.ApprovalStatus.PENDING,
        )
        self.assertTrue(certificate.certificate_number.startswith("BRL-CERT-"))
        self.assertTrue(certificate.is_valid)

    def test_failed_result_does_not_create_application(self):
        result = self.create_result(
            qualification_status=ExaminationResult.QualificationStatus.FAILED,
        )

        certificate = create_completion_certificate_application(result)

        self.assertIsNone(certificate)
        self.assertFalse(
            Certificate.objects.filter(examination_result=result).exists()
        )

    def test_ungraded_result_does_not_create_application(self):
        result = self.create_result(graded=False)

        certificate = create_completion_certificate_application(result)

        self.assertIsNone(certificate)

    def test_application_creation_is_idempotent(self):
        result = self.create_result()

        first = create_completion_certificate_application(result)
        second = create_completion_certificate_application(result)

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(
            Certificate.objects.filter(examination_result=result).count(),
            1,
        )


class CertificateApprovalServiceTests(CertificateTestBase):

    def test_admin_approval_generates_pdf_and_qr_certificate(self):
        certificate = self.create_pending_certificate()

        approved = approve_completion_certificate(
            certificate.pk,
            self.admin,
        )

        approved.refresh_from_db()

        self.assertEqual(
            approved.approval_status,
            Certificate.ApprovalStatus.APPROVED,
        )
        self.assertEqual(approved.approved_by, self.admin)
        self.assertIsNotNone(approved.approved_at)
        self.assertIsNotNone(approved.issued_at)
        self.assertTrue(approved.file)
        self.assertTrue(approved.file.storage.exists(approved.file.name))

        with approved.file.open("rb") as pdf:
            self.assertTrue(pdf.read(5).startswith(b"%PDF-"))

    def test_non_admin_cannot_approve_certificate(self):
        certificate = self.create_pending_certificate()

        with self.assertRaises(Exception):
            approve_completion_certificate(
                certificate.pk,
                self.student_user,
            )

        certificate.refresh_from_db()
        self.assertEqual(
            certificate.approval_status,
            Certificate.ApprovalStatus.PENDING,
        )

    def test_rejected_certificate_records_reason(self):
        certificate = self.create_pending_certificate()

        rejected = reject_completion_certificate(
            certificate.pk,
            self.admin,
            "The application requires further review.",
        )

        self.assertEqual(
            rejected.approval_status,
            Certificate.ApprovalStatus.REJECTED,
        )
        self.assertEqual(
            rejected.rejection_reason,
            "The application requires further review.",
        )
        self.assertEqual(rejected.approved_by, self.admin)
        self.assertFalse(rejected.file)

    def test_rejection_requires_reason(self):
        certificate = self.create_pending_certificate()

        with self.assertRaises(Exception):
            reject_completion_certificate(
                certificate.pk,
                self.admin,
                "   ",
            )

        certificate.refresh_from_db()
        self.assertEqual(
            certificate.approval_status,
            Certificate.ApprovalStatus.PENDING,
        )


class CertificateAPITests(CertificateTestBase):

    def test_public_verification_does_not_expose_student_details(self):
        certificate = self.create_pending_certificate()
        certificate = approve_completion_certificate(
            certificate.pk,
            self.admin,
        )

        client = APIClient()
        response = client.get(
            f"/api/v1/certificates/verify/{certificate.reference}/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "VALID")

        public_data = response.data["certificate"]

        self.assertIn("certificate_number", public_data)
        self.assertNotIn("student", public_data)
        self.assertNotIn("student_username", public_data)
        self.assertNotIn("student_registration_number", public_data)
        self.assertNotIn("email", public_data)
        self.assertNotIn("school_name", public_data)

    def test_student_can_download_own_approved_certificate(self):
        certificate = self.create_pending_certificate()
        certificate = approve_completion_certificate(
            certificate.pk,
            self.admin,
        )

        client = APIClient()
        client.force_authenticate(user=self.student_user)

        response = client.get(
            f"/api/v1/certificates/my/{certificate.pk}/download/"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")

        response.close()

    def test_student_cannot_download_another_students_certificate(self):
        certificate = self.create_pending_certificate()

        certificate = approve_completion_certificate(
            certificate.pk,
            self.admin,
        )

        client = APIClient()
        client.force_authenticate(user=self.other_user)

        response = client.get(
            f"/api/v1/certificates/my/{certificate.pk}/download/"
        )

        self.assertEqual(response.status_code, 404)

    def test_pending_certificate_cannot_be_downloaded(self):
        certificate = self.create_pending_certificate()

        client = APIClient()
        client.force_authenticate(user=self.student_user)

        response = client.get(
            f"/api/v1/certificates/my/{certificate.pk}/download/"
        )

        self.assertEqual(response.status_code, 404)

    def test_student_cannot_access_admin_application_list(self):
        client = APIClient()
        client.force_authenticate(user=self.student_user)

        response = client.get("/api/v1/certificates/")

        self.assertEqual(response.status_code, 403)
