
from django.conf import settings
from django.db import models


class StaffProfile(models.Model):
    class Department(models.TextChoices):
        ADMINISTRATION = "ADMINISTRATION", "Administration"
        COMPETITION = "COMPETITION", "Competition Management"
        FINANCE = "FINANCE", "Finance"
        SUPPORT = "SUPPORT", "Customer Support"
        CONTENT = "CONTENT", "Content Management"
        TECHNICAL = "TECHNICAL", "Technical Support"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="staff_profile",
    )

    employee_id = models.CharField(max_length=50, unique=True)

    department = models.CharField(
        max_length=30,
        choices=Department.choices,
    )

    job_title = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.employee_id} - {self.user.username}"


class AdminAuditLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="administration_audit_logs",
    )

    action = models.CharField(max_length=150)
    module = models.CharField(max_length=100)

    object_type = models.CharField(max_length=100, blank=True)
    object_id = models.CharField(max_length=100, blank=True)

    description = models.TextField(blank=True)

    previous_data = models.JSONField(default=dict, blank=True)
    new_data = models.JSONField(default=dict, blank=True)

    ip_address = models.GenericIPAddressField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - {self.module}"


class SystemConfiguration(models.Model):
    key = models.CharField(max_length=150, unique=True)
    value = models.JSONField(default=dict, blank=True)

    description = models.TextField(blank=True)
    is_public = models.BooleanField(default=False)

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.key
