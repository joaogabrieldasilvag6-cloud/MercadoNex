from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.estoque.models import MovimentacaoEstoque
from apps.produtos.models import Produto
from .models import Compra
from .api_serializers import CompraAPISerializer


class CompraAPIViewSet(viewsets.ModelViewSet):
    queryset = Compra.objects.prefetch_related("itens__produto").select_related("criado_por")
    serializer_class = CompraAPISerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(criado_por=self.request.user)

    def destroy(self, request, *args, **kwargs):
        compra = self.get_object()
        if compra.status != "ABERTA":
            raise ValidationError("Somente compras abertas podem ser excluídas.")
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def finalizar(self, request, pk=None):
        with transaction.atomic():
            compra = Compra.objects.select_for_update().prefetch_related("itens__produto").get(pk=pk)
            if compra.status != "ABERTA":
                raise ValidationError("Somente compras abertas podem ser finalizadas.")
            itens = list(compra.itens.select_related("produto").all())
            if not itens:
                raise ValidationError("Adicione pelo menos um item antes de finalizar.")

            for item in itens:
                produto = Produto.objects.select_for_update().get(pk=item.produto_id)
                anterior = int(produto.quantidade or 0)
                novo = anterior + item.quantidade
                produto.quantidade = novo
                produto.save(update_fields=["quantidade", "data_atualizacao"])
                MovimentacaoEstoque.objects.create(
                    produto=produto, tipo="entrada", quantidade=item.quantidade,
                    estoque_anterior=anterior, estoque_novo=novo,
                    usuario=request.user,
                    observacao=f"Entrada pela compra #{compra.pk}"[:200],
                )

            compra.status = "FINALIZADA"
            compra.data_finalizacao = timezone.now()
            compra.save(update_fields=["status", "data_finalizacao"])

        return Response(self.get_serializer(compra).data)

    @action(detail=True, methods=["post"])
    def cancelar(self, request, pk=None):
        compra = self.get_object()
        if compra.status != "ABERTA":
            raise ValidationError("Somente compras abertas podem ser canceladas.")
        compra.status = "CANCELADA"
        compra.save(update_fields=["status"])
        return Response(self.get_serializer(compra).data)
