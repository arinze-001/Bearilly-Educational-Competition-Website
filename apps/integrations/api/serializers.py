
from rest_framework import serializers

from apps.integrations.models import (
    IntegrationProvider,
    IntegrationConnection,
    AutomationWorkflow,
    WorkflowExecution,
)


class IntegrationProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = IntegrationProvider
        fields = [
            "id",
            "name",
            "slug",
            "category",
            "description",
            "documentation_url",
            "is_available",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]


class IntegrationConnectionSerializer(serializers.ModelSerializer):
    credentials = serializers.DictField(
        child=serializers.JSONField(),
        write_only=True,
        required=False,
    )
    provider_name = serializers.CharField(
        source="provider.name",
        read_only=True,
    )

    class Meta:
        model = IntegrationConnection
        fields = [
            "id",
            "provider",
            "provider_name",
            "name",
            "authentication_type",
            "credentials",
            "configuration",
            "status",
            "is_active",
            "last_tested_at",
            "last_error",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "last_tested_at",
            "last_error",
            "created_by",
            "created_at",
            "updated_at",
        ]

    def validate_provider(self, provider):
        if not provider.is_available:
            raise serializers.ValidationError(
                "This integration provider is currently unavailable."
            )
        return provider

    def create(self, validated_data):
        credentials = validated_data.pop("credentials", None)

        connection = IntegrationConnection(**validated_data)

        if credentials:
            connection.set_credentials(credentials)

        connection.save()
        return connection

    def update(self, instance, validated_data):
        credentials = validated_data.pop("credentials", None)

        for attribute, value in validated_data.items():
            setattr(instance, attribute, value)

        if credentials:
            instance.set_credentials(credentials)

        instance.save()
        return instance


class AutomationWorkflowSerializer(serializers.ModelSerializer):
    class Meta:
        model = AutomationWorkflow
        fields = [
            "id",
            "name",
            "description",
            "trigger_event",
            "conditions",
            "actions",
            "status",
            "is_enabled",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_by",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):
        status = attrs.get(
            "status",
            getattr(self.instance, "status", "DRAFT"),
        )
        is_enabled = attrs.get(
            "is_enabled",
            getattr(self.instance, "is_enabled", False),
        )

        if is_enabled and status != "ACTIVE":
            raise serializers.ValidationError({
                "is_enabled": (
                    "A workflow must have ACTIVE status before it can be enabled."
                )
            })

        return attrs


class WorkflowExecutionSerializer(serializers.ModelSerializer):
    workflow_name = serializers.CharField(
        source="workflow.name",
        read_only=True,
    )

    class Meta:
        model = WorkflowExecution
        fields = [
            "id",
            "workflow",
            "workflow_name",
            "status",
            "trigger_data",
            "execution_result",
            "error_message",
            "attempts",
            "started_at",
            "completed_at",
            "created_at",
        ]
        read_only_fields = fields
