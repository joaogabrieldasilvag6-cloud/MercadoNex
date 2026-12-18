from django.db import transaction
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.produtos.models import Produto
from .models import MovimentacaoEstoque
from .api_serializers import MovimentacaoEstoqueAPISerializer


class MovimentacaoEstoqueAPIViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MovimentacaoEstoque.objects.select_related("produto", "usuario").all()
    serializer_class = MovimentacaoEstoqueAPISerializer
    permission_classes = [IsAuthenticated]

    def _movimentar(self, request, tipo):
        produto_id = request.data.get("produto")
        try:
            quantidade = int(request.data.get("quantidade", 0))
        except (TypeError, ValueError):
            raise ValidationError({"quantidade": "Informe um número inteiro."})

        if quantidade <= 0:
            raise ValidationError({"quantidade": "A quantidade deve ser maior que zero."})

        with transaction.atomic():
            try:
                produto = Produto.objects.select_for_update().get(pk=produto_id)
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
