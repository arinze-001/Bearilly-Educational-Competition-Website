
from django.contrib import admin
from django.urls import include, path


admin.site.site_header = "BEARILLY EDUCATIONAL COMPETITION"
admin.site.site_title = "BEARILLY Admin Portal"
admin.site.index_title = "Welcome to Bearilly Administration"


urlpatterns = [
    path("admin/", admin.site.urls),

    # Authentication and Accounts
    path(
        "api/v1/accounts/",
        include("apps.accounts.api.urls"),
    ),

    # Student Management
    path(
        "api/v1/students/",
        include("apps.students.api.urls"),
    ),

    # Competition Management
    path(
        "api/v1/competitions/",
        include("apps.competition.api.urls"),
    ),

    # Examination Management
    path(
        "api/v1/examinations/",
        include("apps.examinations.api.urls"),
    ),

    # Examination Results
    path(
        "api/v1/results/",
        include("apps.results.api.urls"),
    ),

    # Prize Centre
    path(
        "api/v1/prizes/",
        include("apps.prizes.api.urls"),
    ),

    # Stage Two: Video Submissions and AI Assessment
    path(
        "api/v1/submissions/",
        include("apps.submissions.api.urls"),
    ),

    # Stage Three: Student Products and Marketplace
    path(
        "api/v1/products/",
        include("apps.products.api.urls"),
    ),

    # Stage Four: Finale, Judging, Rankings and Winners
    path(
        "api/v1/finale/",
        include("apps.finale.api.urls"),
    ),

    # Notifications and Common Services
    path(
        "api/v1/",
        include("apps.common.api.urls"),
    ),
]
