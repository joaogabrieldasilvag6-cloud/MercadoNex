from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.estoque.models import MovimentacaoEstoque
from apps.produtos.models import Produto
from apps.core.tenancy import get_user_mercadinho, require_user_mercadinho
from apps.core.utils import tipo_usuario, ADMIN, GERENTE
from .models import Compra
from .api_serializers import CompraAPISerializer


class CompraAPIViewSet(viewsets.ModelViewSet):
    queryset = Compra.objects.none()

    def get_queryset(self):
        mercadinho = get_user_mercadinho(self.request.user)
        if mercadinho is None:
            return Compra.objects.none()
        return Compra.objects.filter(mercadinho=mercadinho).prefetch_related("itens__produto").select_related("criado_por")
    serializer_class = CompraAPISerializer
    permission_classes = [IsAuthenticated]

    def _exigir_gestor(self):
        if tipo_usuario(self.request.user) not in (ADMIN, GERENTE):
            raise PermissionDenied("Somente gerentes e administradores podem gerenciar compras.")

    def perform_create(self, serializer):
        self._exigir_gestor()
        mercadinho = require_user_mercadinho(self.request.user)
        for item in serializer.validated_data.get("itens", []):
            if item["produto"].mercadinho_id != mercadinho.id:
                raise ValidationError({"itens": "Todos os produtos devem pertencer ao seu mercadinho."})
        serializer.save(criado_por=self.request.user, mercadinho=mercadinho)

    def perform_update(self, serializer):
        self._exigir_gestor()
        mercadinho = require_user_mercadinho(self.request.user)
        for item in serializer.validated_data.get("itens", []):
            if item["produto"].mercadinho_id != mercadinho.id:
                raise ValidationError({"itens": "Todos os produtos devem pertencer ao seu mercadinho."})
        serializer.save()

    def destroy(self, request, *args, **kwargs):
        self._exigir_gestor()
        compra = self.get_object()
        if compra.status != "ABERTA":
            raise ValidationError("Somente compras abertas podem ser excluídas.")
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def finalizar(self, request, pk=None):
        self._exigir_gestor()
        with transaction.atomic():
            compra = self.get_queryset().select_for_update().prefetch_related("itens__produto").get(pk=pk)
            if compra.status != "ABERTA":
                raise ValidationError("Somente compras abertas podem ser finalizadas.")
            itens = list(compra.itens.select_related("produto").all())
            if not itens:
                raise ValidationError("Adicione pelo menos um item antes de finalizar.")

            for item in itens:
                produto = Produto.objects.select_for_update().get(pk=item.produto_id, mercadinho=compra.mercadinho)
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
        self._exigir_gestor()
        compra = self.get_object()
        if compra.status != "ABERTA":
            raise ValidationError("Somente compras abertas podem ser canceladas.")
        compra.status = "CANCELADA"
        compra.save(update_fields=["status"])
        return Response(self.get_serializer(compra).data)
