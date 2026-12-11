
import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load private environment variables
load_dotenv(BASE_DIR / ".env")

# Security
SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
if not SECRET_KEY:
    raise ImproperlyConfigured(
        "Set SECRET_KEY in the environment or .env file."
    )

DEBUG = os.getenv("DEBUG", "False").strip().lower() in (
    "true", "1", "yes"
)

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        "ALLOWED_HOSTS", "127.0.0.1,localhost"
    ).split(",")
    if host.strip()
]

# Application definition
INSTALLED_APPS = [
    # Django applications
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party applications
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "drf_spectacular",

    # Core application and custom user model
    "apps.core.apps.CoreConfig",

    # BEARILLY applications
    "apps.accounts.apps.AccountsConfig",
    "apps.students.apps.StudentsConfig",
    "apps.teachers.apps.TeachersConfig",
    "apps.competition.apps.CompetitionConfig",
    "apps.examinations.apps.ExaminationsConfig",
    "apps.results.apps.ResultsConfig",
    "apps.prizes.apps.PrizesConfig",
    "apps.submissions.apps.SubmissionsConfig",
    "apps.products.apps.ProductsConfig",
    "apps.administration.apps.AdministrationConfig",
    "apps.finale.apps.FinaleConfig",
    "apps.common.apps.CommonConfig",
    "apps.certificates.apps.CertificatesConfig",

    # AI Integration and Automation
    "apps.integrations.apps.IntegrationsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Custom user model
AUTH_USER_MODEL = "accounts.User"

# Database
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.core.api.authentication.PasswordBoundJWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "login": "10/minute",
        "token_refresh": "20/minute",
        "register": "5/hour",
        "password_reset": "5/hour",
        "password_reset_confirm": "10/hour",
    },
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

# API documentation
SPECTACULAR_SETTINGS = {
    "TITLE": "Bearilly Competition API",
    "DESCRIPTION": (
        "Backend API for the Bearilly Educational Competition Platform."
    ),
    "VERSION": "1.0.0",
}

# Frontend origins
CORS_ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:3000,http://localhost:5173,"
        "http://127.0.0.1:3000,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

FRONTEND_URL = os.getenv(
    "FRONTEND_URL", "http://localhost:5173"
).strip().rstrip("/")

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "Asia/Dubai"
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# Email configuration
EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND",
    "django.core.mail.backends.console.EmailBackend",
)
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() in (
    "true", "1", "yes"
)
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "")
EMAIL_TIMEOUT = 20

# BEARILLY password recovery
FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173",
)

PASSWORD_RESET_TIMEOUT = 3600

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# User-uploaded media files
MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "bearilly" / "media"

# Gemini AI video assessment
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

# Flutterwave payment gateway configuration
FLUTTERWAVE_MODE = os.getenv(
    "FLUTTERWAVE_MODE", "sandbox"
).lower()

FLUTTERWAVE_SECRET_KEY = os.getenv("FLUTTERWAVE_SECRET_KEY", "")
FLUTTERWAVE_SECRET_HASH = os.getenv("FLUTTERWAVE_SECRET_HASH", "")

FLUTTERWAVE_BASE_URL = os.getenv(
    "FLUTTERWAVE_BASE_URL",
    "https://api.flutterwave.com/v3",
).rstrip("/")

# Start with NGN until additional currencies are verified
# for the BEARILLY merchant account.
FLUTTERWAVE_ALLOWED_CURRENCIES = tuple(
    currency.strip().upper()
    for currency in os.getenv(
        "FLUTTERWAVE_ALLOWED_CURRENCIES",
        "NGN",
    ).split(",")
    if currency.strip()
)

FLUTTERWAVE_REQUEST_TIMEOUT = int(
    os.getenv("FLUTTERWAVE_REQUEST_TIMEOUT", "20")
)

FLUTTERWAVE_REDIRECT_URL = os.getenv(
    "FLUTTERWAVE_REDIRECT_URL",
    "http://localhost:5173/payment/return",
)
