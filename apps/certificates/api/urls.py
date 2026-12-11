from django.urls import path

from apps.certificates.api import views


urlpatterns = [
    path(
        "",
        views.CertificateApplicationListView.as_view(),
        name="certificate-application-list",
    ),
    path(
        "eligible-results/",
        views.EligibleCertificateResultsView.as_view(),
        name="certificate-eligible-results",
    ),
    path(
        "create/",
        views.CreateCompletionCertificateView.as_view(),
        name="certificate-create",
    ),
    path(
        "<int:certificate_id>/approve/",
        views.ApproveCompletionCertificateView.as_view(),
        name="certificate-approve",
    ),
    path(
        "<int:certificate_id>/reject/",
        views.RejectCompletionCertificateView.as_view(),
        name="certificate-reject",
    ),
    path(
        "verify/<uuid:reference>/",
        views.PublicCertificateVerificationView.as_view(),
        name="certificate-verify",
    ),
    path(
        "my/",
        views.StudentCertificateListView.as_view(),
        name="student-certificate-list",
    ),
    path(
        "my/<int:certificate_id>/download/",
        views.StudentCertificateDownloadView.as_view(),
        name="student-certificate-download",
    ),
]
