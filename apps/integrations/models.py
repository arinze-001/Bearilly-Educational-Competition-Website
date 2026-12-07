
from django.conf import settings
from django.db import models
from django.utils import timezone

from .services.encryption import (
    encrypt_credential,
    decrypt_credential,
)


class IntegrationProvider(models.Model):
    class Category(models.TextChoices):
        AI = "AI", "Artificial Intelligence"
        EMAIL = "EMAIL", "Email"
        MESSAGING = "MESSAGING", "Messaging"
        AUTOMATION = "AUTOMATION", "Automation"
        STORAGE = "STORAGE", "Cloud Storage"
        PAYMENT = "PAYMENT", "Payment"
        MEETING = "MEETING", "Meetings"
        OTHER = "OTHER", "Other"

    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=100, unique=True)
    category = models.CharField(
        max_length=20,
        choices=Category.choices,
        default=Category.OTHER,
    )
    description = models.TextField(blank=True)
    documentation_url = models.URLField(blank=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["category", "name"]
        verbose_name = "Integration Provider"
        verbose_name_plural = "Integration Providers"

    def __str__(self):
        return self.name


class IntegrationConnection(models.Model):
    class Status(models.TextChoices):
        DISCONNECTED = "DISCONNECTED", "Disconnected"
        CONNECTED = "CONNECTED", "Connected"
        ERROR = "ERROR", "Error"
        DISABLED = "DISABLED", "Disabled"

    class AuthenticationType(models.TextChoices):
        API_KEY = "API_KEY", "API Key"
        OAUTH2 = "OAUTH2", "OAuth 2.0"
        BEARER = "BEARER", "Bearer Token"
        BASIC = "BASIC", "Basic Authentication"
        NONE = "NONE", "No Authentication"

    provider = models.ForeignKey(
        IntegrationProvider,
        on_delete=models.PROTECT,
        related_name="connections",
    )
    name = models.CharField(max_length=150)
    authentication_type = models.CharField(
        max_length=20,
        choices=AuthenticationType.choices,
        default=AuthenticationType.API_KEY,
    )
    encrypted_credentials = models.TextField(blank=True)
    configuration = models.JSONField(default=dict, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DISCONNECTED,
    )
    is_active = models.BooleanField(default=True)
    last_tested_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_integrations",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["provider__name", "name"]

    def __str__(self):
        return f"{self.provider.name} - {self.name}"

    def set_credentials(self, credentials):
        if not isinstance(credentials, dict):
            raise ValueError("Credentials must be supplied as a dictionary.")

        import json

        self.encrypted_credentials = encrypt_credential(
            json.dumps(credentials)
        )

    def get_credentials(self):
        if not self.encrypted_credentials:
            return {}

        import json

        return json.loads(
            decrypt_credential(self.encrypted_credentials)
        )


class AutomationWorkflow(models.Model):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        ACTIVE = "ACTIVE", "Active"
        PAUSED = "PAUSED", "Paused"
        ARCHIVED = "ARCHIVED", "Archived"

    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    trigger_event = models.CharField(max_length=150)
    conditions = models.JSONField(default=list, blank=True)
    actions = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
    )
    is_enabled = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_automation_workflows",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.name


class WorkflowExecution(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        RUNNING = "RUNNING", "Running"
        SUCCESS = "SUCCESS", "Successful"
        FAILED = "FAILED", "Failed"
        RETRYING = "RETRYING", "Retrying"
        CANCELLED = "CANCELLED", "Cancelled"

    workflow = models.ForeignKey(
        AutomationWorkflow,
        on_delete=models.CASCADE,
        related_name="executions",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    trigger_data = models.JSONField(default=dict, blank=True)
    execution_result = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    attempts = models.PositiveIntegerField(default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.workflow.name} - {self.status}"

    def mark_started(self):
        self.status = self.Status.RUNNING
        self.started_at = timezone.now()
        self.attempts += 1
        self.save(update_fields=[
            "status",
            "started_at",
            "attempts",
        ])

    def mark_completed(self, result=None):
        self.status = self.Status.SUCCESS
        self.execution_result = result or {}
        self.completed_at = timezone.now()
        self.save(update_fields=[
            "status",
            "execution_result",
            "completed_at",
        ])

    def mark_failed(self, error):
        self.status = self.Status.FAILED
        self.error_message = str(error)
        self.completed_at = timezone.now()
        self.save(update_fields=[
            "status",
            "error_message",
            "completed_at",
        ])
