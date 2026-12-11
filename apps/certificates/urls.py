from django.urls import include, path


urlpatterns = [
    path("", include("apps.certificates.api.urls")),
]
