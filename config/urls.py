
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path


# BEARILLY Admin Portal Branding
admin.site.site_header = "BEARILLY EDUCATIONAL COMPETITION"
admin.site.site_title = "BEARILLY Admin Portal"
admin.site.index_title = "Welcome to Bearilly Administration"


urlpatterns = [
    # Django Administration
    path("admin/", admin.site.urls),

    # Authentication and Accounts
    path("api/v1/accounts/", include("apps.accounts.api.urls")),

    # Student Management
    path("api/v1/students/", include("apps.students.api.urls")),

    # Teacher Management
    path("api/v1/teachers/", include("apps.teachers.api.urls")),

    # Competition Management
    path("api/v1/competitions/", include("apps.competition.api.urls")),

    # Examination Management
    path("api/v1/examinations/", include("apps.examinations.api.urls")),

    # Examination Results
    path("api/v1/results/", include("apps.results.api.urls")),

    # Prize Centre
    path("api/v1/prizes/", include("apps.prizes.api.urls")),

    # Video Submissions and AI Assessment
    path("api/v1/submissions/", include("apps.submissions.api.urls")),

    # Student Products and Marketplace
    path("api/v1/products/", include("apps.products.api.urls")),

    # Finale, Judging, Rankings and Winners
    path("api/v1/finale/", include("apps.finale.api.urls")),

    # Awards and Certificates
    path("api/v1/certificates/", include("apps.certificates.urls")),

    # AI Integration and Automation
    path("api/v1/integrations/", include("apps.integrations.api.urls")),

    # Administration API
    path("api/v1/admin/", include("apps.core.api.admin_urls")),

    # Notifications and Common Services
    path("api/v1/", include("apps.common.api.urls")),
]


# Serve uploaded media files during local development.
if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL,
        document_root=settings.MEDIA_ROOT,
    )

