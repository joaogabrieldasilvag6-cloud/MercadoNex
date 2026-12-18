from rest_framework.routers import DefaultRouter
from .api_views import CompraAPIViewSet

router = DefaultRouter()
router.register("", CompraAPIViewSet, basename="api-compras")
urlpatterns = router.urls
