
from django.contrib import admin
from django.urls import include, path


admin.site.site_header = "BEARILLY EDUCATIONAL COMPETITION"
admin.site.site_title = "BEARILLY Admin Portal"
admin.site.index_title = "Welcome to Bearilly Administration"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/v1/", include("apps.core.api.urls")),
]
