from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.produtos.models import Produto
from apps.core.tenancy import get_user_mercadinho, require_user_mercadinho
from apps.core.utils import tipo_usuario, ADMIN, GERENTE
from .models import MovimentacaoEstoque
from .api_serializers import MovimentacaoEstoqueAPISerializer


class MovimentacaoEstoqueAPIViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MovimentacaoEstoque.objects.none()

    def get_queryset(self):
        mercadinho = get_user_mercadinho(self.request.user)
        if mercadinho is None:
            return MovimentacaoEstoque.objects.none()
        return MovimentacaoEstoque.objects.filter(produto__mercadinho=mercadinho).select_related("produto", "usuario")
    serializer_class = MovimentacaoEstoqueAPISerializer
    permission_classes = [IsAuthenticated]

    def _movimentar(self, request, tipo):
        if tipo_usuario(request.user) not in (ADMIN, GERENTE):
            raise PermissionDenied("Somente gerentes e administradores podem movimentar o estoque.")
        produto_id = request.data.get("produto")
        try:
            quantidade = int(request.data.get("quantidade", 0))
        except (TypeError, ValueError):
            raise ValidationError({"quantidade": "Informe um número inteiro."})

        if quantidade <= 0:
            raise ValidationError({"quantidade": "A quantidade deve ser maior que zero."})

        with transaction.atomic():
            try:
                produto = Produto.objects.select_for_update().get(pk=produto_id, mercadinho=require_user_mercadinho(request.user))
            except Produto.DoesNotExist:
                raise ValidationError({"produto": "Produto não encontrado."})

            anterior = int(produto.quantidade or 0)
            if tipo == "entrada":
                novo = anterior + quantidade
            elif tipo == "saida":
                if quantidade > anterior:
                    raise ValidationError({"quantidade": "Estoque insuficiente."})
                novo = anterior - quantidade
            else:
                novo = quantidade

            produto.quantidade = novo
            produto.save(update_fields=["quantidade", "data_atualizacao"])

            movimento = MovimentacaoEstoque.objects.create(
                produto=produto,
                tipo=tipo,
                quantidade=quantidade if tipo != "ajuste" else abs(novo - anterior),
                estoque_anterior=anterior,
                estoque_novo=novo,
                usuario=request.user,
                observacao=str(request.data.get("observacao", ""))[:200],
            )

        return Response(
            MovimentacaoEstoqueAPISerializer(movimento).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=False, methods=["post"])
    def entrada(self, request):
        return self._movimentar(request, "entrada")

    @action(detail=False, methods=["post"])
    def saida(self, request):
        return self._movimentar(request, "saida")

    @action(detail=False, methods=["post"])
    def ajuste(self, request):
        return self._movimentar(request, "ajuste")
