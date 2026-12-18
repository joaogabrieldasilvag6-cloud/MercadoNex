from rest_framework.routers import DefaultRouter
from .api_views import MovimentacaoEstoqueAPIViewSet

router = DefaultRouter()
router.register("", MovimentacaoEstoqueAPIViewSet, basename="api-estoque")
urlpatterns = router.urls
