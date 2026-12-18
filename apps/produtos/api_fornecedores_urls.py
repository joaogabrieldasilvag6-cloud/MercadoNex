from django.urls import path
from .api_catalogo_views import FornecedoresAPIView

urlpatterns = [path("", FornecedoresAPIView.as_view(), name="api-fornecedores")]
