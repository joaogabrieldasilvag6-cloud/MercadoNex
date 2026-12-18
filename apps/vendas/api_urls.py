from rest_framework.routers import DefaultRouter
from .api_views import VendaAPIViewSet

router = DefaultRouter()
router.register("", VendaAPIViewSet, basename="api-vendas")
urlpatterns = router.urls
