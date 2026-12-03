from django.urls import include, path

app_name = "finale"

urlpatterns = [
    path(
        "api/",
        include("apps.finale.api.urls"),
    ),
]