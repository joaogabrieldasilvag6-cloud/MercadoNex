from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.estoque.models import MovimentacaoEstoque
from apps.produtos.models import Produto
from .models import Venda, ItemVenda
from .api_serializers import VendaAPISerializer


class VendaAPIViewSet(viewsets.ModelViewSet):
    queryset = Venda.objects.select_related("cliente").prefetch_related("itens__produto").all()
    serializer_class = VendaAPISerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def perform_create(self, serializer):
        serializer.save(status="ABERTA")

    def partial_update(self, request, *args, **kwargs):
        venda = self.get_object()
        if venda.status != "ABERTA":
            raise ValidationError("Somente vendas abertas podem ser editadas.")
        return super().partial_update(request, *args, **kwargs)

    @action(detail=True, methods=["post"])
    def adicionar_item(self, request, pk=None):
        venda = self.get_object()
        if venda.status != "ABERTA":
            raise ValidationError("Só é possível adicionar itens a uma venda aberta.")
        try:
            produto_id = int(request.data.get("produto"))
            quantidade = int(request.data.get("quantidade", 1))
        except (TypeError, ValueError):
            raise ValidationError("Informe produto e quantidade válidos.")
        if quantidade <= 0:
            raise ValidationError({"quantidade": "A quantidade deve ser maior que zero."})

        try:
            produto = Produto.objects.get(pk=produto_id, status=True)
        except Produto.DoesNotExist:
            raise ValidationError({"produto": "Produto não encontrado ou inativo."})

        preco = Decimal(produto.preco_venda)
        subtotal = preco * quantidade
        ItemVenda.objects.create(
            venda=venda, produto=produto, quantidade=quantidade,
            preco_unitario=preco, subtotal=subtotal,
        )
        venda.total = sum((item.subtotal for item in venda.itens.all()), Decimal("0.00"))
        venda.valor_final = max(Decimal("0.00"), venda.total - Decimal(venda.desconto or 0))
        venda.save(update_fields=["total", "valor_final"])
        return Response(self.get_serializer(venda).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def finalizar(self, request, pk=None):
        with transaction.atomic():
            venda = Venda.objects.select_for_update().get(pk=pk)
            if venda.status != "ABERTA":
                raise ValidationError("Somente vendas abertas podem ser finalizadas.")
            itens = list(venda.itens.select_related("produto").all())
            if not itens:
                raise ValidationError("Adicione pelo menos um item à venda.")
            for item in itens:
                produto = Produto.objects.select_for_update().get(pk=item.produto_id)
                anterior = int(produto.quantidade or 0)
                if item.quantidade > anterior:
                    raise ValidationError(
                        {"estoque": f"Estoque insuficiente para {produto.nome}. Disponível: {anterior}."}
                    )
                novo = anterior - item.quantidade
                produto.quantidade = novo
                produto.save(update_fields=["quantidade", "data_atualizacao"])
                MovimentacaoEstoque.objects.create(
                    produto=produto, venda_id=venda.pk, tipo="saida",
                    quantidade=item.quantidade, estoque_anterior=anterior,
                    estoque_novo=novo, usuario=request.user,
                    observacao=f"Saída pela venda #{venda.pk}"[:200],
                )
            venda.status = "FINALIZADA"
            if not venda.valor_final:
                venda.valor_final = max(Decimal("0.00"), venda.total - Decimal(venda.desconto or 0))
            venda.save(update_fields=["status", "valor_final"])
        return Response(self.get_serializer(venda).data)

    @action(detail=True, methods=["post"])
    def cancelar(self, request, pk=None):
        with transaction.atomic():
            venda = Venda.objects.select_for_update().get(pk=pk)
            if venda.status == "CANCELADA":
                raise ValidationError("Esta venda já está cancelada.")
            if venda.status == "FINALIZADA":
                for item in venda.itens.select_related("produto").all():
                    produto = Produto.objects.select_for_update().get(pk=item.produto_id)
                    anterior = int(produto.quantidade or 0)
                    novo = anterior + item.quantidade
                    produto.quantidade = novo
                    produto.save(update_fields=["quantidade", "data_atualizacao"])
                    MovimentacaoEstoque.objects.create(
                        produto=produto, venda_id=venda.pk, tipo="devolucao",
                        quantidade=item.quantidade, estoque_anterior=anterior,
                        estoque_novo=novo, usuario=request.user,
                        observacao=f"Devolução pelo cancelamento da venda #{venda.pk}"[:200],
                    )
            venda.status = "CANCELADA"
            venda.save(update_fields=["status"])
        return Response(self.get_serializer(venda).data)

    def destroy(self, request, *args, **kwargs):
        raise ValidationError("Vendas não podem ser excluídas pela API. Utilize o endpoint cancelar.")
