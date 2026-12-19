from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import Produto
from apps.core.utils import escopo


class CategoriasAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        valores = (
            escopo(Produto.objects.all(), request.user).exclude(categoria__isnull=True)
            .exclude(categoria__exact="")
            .values_list("categoria", flat=True)
            .distinct().order_by("categoria")
        )
        return Response([{"nome": valor} for valor in valores])


class FornecedoresAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        valores = (
            escopo(Produto.objects.all(), request.user).exclude(fornecedor__isnull=True)
            .exclude(fornecedor__exact="")
            .values_list("fornecedor", flat=True)
            .distinct().order_by("fornecedor")
        )
        return Response([{"nome": valor} for valor in valores])
