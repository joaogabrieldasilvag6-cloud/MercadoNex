from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Produto
from .api_serializers import ProdutoAPISerializer


class ProdutoAPIViewSet(viewsets.ModelViewSet):
    queryset = Produto.objects.all().order_by("-id")
    serializer_class = ProdutoAPISerializer
    permission_classes = [IsAuthenticated]
