
import io

from django.http import FileResponse
from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.finale.models import Certificate
from apps.results.models import ExaminationResult
from apps.finale.services import (
    FinaleServiceError,
    is_finale_administrator,
)
from apps.certificates.services import (
    approve_completion_certificate,
    reject_completion_certificate,
    create_completion_certificate_application,
    generate_certificate_pdf,
)
from apps.certificates.api.serializers import (
    CertificateApplicationSerializer,
    CertificateRejectionSerializer,
    PublicCertificateVerificationSerializer,
    StudentCertificateSerializer,
    EligibleExamResultSerializer,
    CreateCompletionCertificateSerializer,
)


class IsFinaleAdministrator(permissions.BasePermission):
    def has_permission(self, request, view):
        return is_finale_administrator(request.user)


class CertificateApplicationListView(generics.ListAPIView):
    serializer_class = CertificateApplicationSerializer
    permission_classes = [IsFinaleAdministrator]

    def get_queryset(self):
        queryset = Certificate.objects.select_related(
            "student__user",
            "winner",
            "examination_result",
            "approved_by",
        ).order_by("-id")

        approval_status = self.request.query_params.get("approval_status")
        if approval_status:
            queryset = queryset.filter(
                approval_status=approval_status.upper()
            )

        return queryset


class StudentCertificateListView(generics.ListAPIView):
    serializer_class = StudentCertificateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Certificate.objects.filter(
            student__user=self.request.user
        ).order_by("-id")


class ApproveCompletionCertificateView(APIView):
    permission_classes = [IsFinaleAdministrator]

    def post(self, request, certificate_id):
        try:
            certificate = approve_completion_certificate(
                certificate_id,
                request.user,
            )
        except (FinaleServiceError, Certificate.DoesNotExist) as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            CertificateApplicationSerializer(certificate).data
        )


class RejectCompletionCertificateView(APIView):
    permission_classes = [IsFinaleAdministrator]

    def post(self, request, certificate_id):
        serializer = CertificateRejectionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            certificate = reject_completion_certificate(
                certificate_id,
                request.user,
                serializer.validated_data["reason"],
            )
        except (FinaleServiceError, Certificate.DoesNotExist) as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            CertificateApplicationSerializer(certificate).data
        )


class PublicCertificateVerificationView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, reference):
        certificate = get_object_or_404(
            Certificate,
            reference=reference,
        )

        is_verified = (
            certificate.approval_status
            == Certificate.ApprovalStatus.APPROVED
            and certificate.is_valid
            and certificate.issued_at is not None
            and bool(certificate.file)
        )

        return Response(
            {
                "status": "VALID" if is_verified else "INVALID",
                "certificate": PublicCertificateVerificationSerializer(
                    certificate
                ).data,
                "organization": "BEARILLY",
            }
        )


class StudentCertificateDownloadView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, certificate_id):
        certificate = get_object_or_404(
            Certificate.objects.select_related(
                "student__user",
                "examination_result",
                "winner",
            ),
            id=certificate_id,
            student__user=request.user,
            approval_status=Certificate.ApprovalStatus.APPROVED,
            is_valid=True,
        )

        if certificate.issued_at is None:
            return Response(
                {"detail": "Certificate has not been issued."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Generate the latest certificate design in memory.
        # Do not overwrite the existing official stored PDF.
        pdf_content = generate_certificate_pdf(
            certificate,
            save_to_certificate=False,
        )

        return FileResponse(
            io.BytesIO(pdf_content),
            as_attachment=True,
            filename=f"{certificate.certificate_number}.pdf",
            content_type="application/pdf",
        )


class EligibleCertificateResultsView(generics.ListAPIView):
    serializer_class = EligibleExamResultSerializer
    permission_classes = [IsFinaleAdministrator]

    def get_queryset(self):
        existing_result_ids = Certificate.objects.filter(
            examination_result__isnull=False
        ).values_list("examination_result_id", flat=True)

        return (
            ExaminationResult.objects
            .filter(
                qualification_status=ExaminationResult.QualificationStatus.PASSED,
                graded_at__isnull=False,
            )
            .exclude(id__in=existing_result_ids)
            .select_related(
                "student__user",
                "competition",
                "category",
            )
            .order_by("-graded_at")
        )


class CreateCompletionCertificateView(APIView):
    permission_classes = [IsFinaleAdministrator]

    def post(self, request):
        serializer = CreateCompletionCertificateSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        result_id = serializer.validated_data["examination_result_id"]

        result = ExaminationResult.objects.filter(
            id=result_id,
            qualification_status=ExaminationResult.QualificationStatus.PASSED,
            graded_at__isnull=False,
        ).select_related("student__user").first()

        if result is None:
            return Response(
                {
                    "detail": (
                        "Only students with passed and graded examination "
                        "results are eligible for certificates."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if Certificate.objects.filter(
            examination_result=result
        ).exists():
            return Response(
                {
                    "detail": (
                        "A certificate application already exists "
                        "for this examination result."
                    )
                },
                status=status.HTTP_409_CONFLICT,
            )

        try:
            certificate = create_completion_certificate_application(result)
        except (FinaleServiceError, Certificate.DoesNotExist) as error:
            return Response(
                {"detail": str(error)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if certificate is None:
            return Response(
                {"detail": "This examination result is not eligible."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            CertificateApplicationSerializer(certificate).data,
            status=status.HTTP_201_CREATED,
        )
