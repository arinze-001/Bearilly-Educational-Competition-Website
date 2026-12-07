
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.integrations.models import (
    IntegrationProvider,
    IntegrationConnection,
    AutomationWorkflow,
    WorkflowExecution,
)
from apps.integrations.permissions import IsBearillyAdmin
from apps.integrations.api.serializers import (
    IntegrationProviderSerializer,
    IntegrationConnectionSerializer,
    AutomationWorkflowSerializer,
    WorkflowExecutionSerializer,
)
from apps.integrations.services.connection_tester import (
    test_connection,
)


class IntegrationProviderViewSet(viewsets.ModelViewSet):
    queryset = IntegrationProvider.objects.all()
    serializer_class = IntegrationProviderSerializer
    permission_classes = [IsAuthenticated, IsBearillyAdmin]


class IntegrationConnectionViewSet(viewsets.ModelViewSet):
    queryset = IntegrationConnection.objects.select_related(
        "provider",
        "created_by",
    )
    serializer_class = IntegrationConnectionSerializer
    permission_classes = [IsAuthenticated, IsBearillyAdmin]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    @action(detail=True, methods=["post"], url_path="test-connection")
    def test_connection(self, request, pk=None):
        """
        Test a saved integration connection.

        Only authorized BEARILLY administrators can access this action.
        """

        connection = self.get_object()

        result = test_connection(connection)

        if result.get("success"):
            return Response(
                result,
                status=status.HTTP_200_OK,
            )

        return Response(
            result,
            status=status.HTTP_502_BAD_GATEWAY,
        )


class AutomationWorkflowViewSet(viewsets.ModelViewSet):
    queryset = AutomationWorkflow.objects.select_related("created_by")
    serializer_class = AutomationWorkflowSerializer
    permission_classes = [IsAuthenticated, IsBearillyAdmin]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class WorkflowExecutionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WorkflowExecution.objects.select_related("workflow")
    serializer_class = WorkflowExecutionSerializer
    permission_classes = [IsAuthenticated, IsBearillyAdmin]
