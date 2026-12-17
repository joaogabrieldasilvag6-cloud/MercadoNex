from django.urls import path
from .api_catalogo_views import CategoriasAPIView

urlpatterns = [path("", CategoriasAPIView.as_view(), name="api-categorias")]
