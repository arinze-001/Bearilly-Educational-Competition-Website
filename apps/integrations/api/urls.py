
from rest_framework.routers import DefaultRouter

from apps.integrations.api.views import (
    IntegrationProviderViewSet,
    IntegrationConnectionViewSet,
    AutomationWorkflowViewSet,
    WorkflowExecutionViewSet,
)

router = DefaultRouter()

router.register(
    "providers",
    IntegrationProviderViewSet,
    basename="integration-provider",
)

router.register(
    "connections",
    IntegrationConnectionViewSet,
    basename="integration-connection",
)

router.register(
    "workflows",
    AutomationWorkflowViewSet,
    basename="automation-workflow",
)

router.register(
    "executions",
    WorkflowExecutionViewSet,
    basename="workflow-execution",
)

urlpatterns = router.urls
