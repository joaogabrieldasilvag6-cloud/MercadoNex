from rest_framework.routers import DefaultRouter
from .api_views import ProdutoAPIViewSet

router = DefaultRouter()
router.register("", ProdutoAPIViewSet, basename="api-produtos")
urlpatterns = router.urls
