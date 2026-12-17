
from rest_framework.routers import DefaultRouter
from .api_views import ClienteViewSet

router = DefaultRouter()
router.register("", ClienteViewSet, basename="api-clientes")

urlpatterns = router.urls
