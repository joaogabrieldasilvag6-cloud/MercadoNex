from decimal import Decimal
from datetime import timedelta
from django.db import transaction
from django.conf import settings
from django.utils import timezone
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.estoque.models import MovimentacaoEstoque
from apps.clientes.models import Cliente
from apps.financeiro.models import Movimentacao
from apps.financeiro.services import registrar_venda
from apps.core.tenancy import get_user_mercadinho, require_user_mercadinho
from apps.produtos.models import Produto
from .models import Venda, ItemVenda, EstornoVenda
from .api_serializers import VendaAPISerializer


class VendaAPIViewSet(viewsets.ModelViewSet):
    queryset = Venda.objects.select_related("cliente").prefetch_related("itens__produto").all()
    serializer_class = VendaAPISerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "head", "options"]

    def get_queryset(self):
        mercadinho = get_user_mercadinho(self.request.user)
        if mercadinho is None:
            return Venda.objects.none()
        return Venda.objects.filter(mercadinho=mercadinho).select_related("cliente").prefetch_related("itens__produto")

    def perform_create(self, serializer):
        mercadinho = require_user_mercadinho(self.request.user)
        cliente = serializer.validated_data.get("cliente")
        if cliente and cliente.mercadinho_id != mercadinho.id:
            raise ValidationError({"cliente": "O cliente não pertence ao seu mercadinho."})
        serializer.save(status="ABERTA", mercadinho=mercadinho)

    def perform_update(self, serializer):
        mercadinho = require_user_mercadinho(self.request.user)
        cliente = serializer.validated_data.get("cliente", serializer.instance.cliente)
        if cliente and cliente.mercadinho_id != mercadinho.id:
            raise ValidationError({"cliente": "O cliente não pertence ao seu mercadinho."})
        serializer.save()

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
            produto = Produto.objects.get(pk=produto_id, mercadinho=require_user_mercadinho(request.user), status=True)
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
        mercadinho = require_user_mercadinho(request.user)
        if getattr(settings, "CAIXA_OBRIGATORIO", False):
            from apps.caixa.services import sessao_aberta
            if sessao_aberta(mercadinho) is None:
                raise ValidationError("Abra o caixa antes de finalizar vendas.")
        with transaction.atomic():
            venda = Venda.objects.filter(mercadinho=mercadinho).select_for_update().get(pk=pk)
            if venda.status != "ABERTA":
                raise ValidationError("Somente vendas abertas podem ser finalizadas.")
            itens = list(venda.itens.select_related("produto").all())
            if not itens:
                raise ValidationError("Adicione pelo menos um item à venda.")
            if venda.forma_pagamento not in {"DINHEIRO", "PIX", "DEBITO", "CREDITO", "CARTAO", "FIADO"}:
                raise ValidationError({"forma_pagamento": "Informe uma forma de pagamento válida."})
            if venda.cliente_id and venda.cliente.mercadinho_id != mercadinho.id:
                raise ValidationError({"cliente": "O cliente não pertence a este mercadinho."})

            subtotal = sum((Decimal(item.subtotal) for item in itens), Decimal("0.00"))
            desconto = Decimal(venda.desconto or 0)
            if desconto < 0 or desconto > subtotal:
                raise ValidationError({"desconto": "O desconto deve estar entre zero e o subtotal."})
            valor_final = (subtotal - desconto).quantize(Decimal("0.01"))

            cliente = None
            novo_saldo_fiado = None
            if venda.forma_pagamento == "FIADO":
                if not venda.cliente_id:
                    raise ValidationError({"cliente": "Venda fiada exige um cliente."})
                try:
                    cliente = Cliente.objects.select_for_update().get(
                        pk=venda.cliente_id, mercadinho=mercadinho
                    )
                except Cliente.DoesNotExist:
                    raise ValidationError({"cliente": "Cliente não pertence a este mercadinho."})
                if not cliente.ativo_fiado:
                    raise ValidationError({"cliente": "O fiado deste cliente está desativado."})
                novo_saldo_fiado = (Decimal(cliente.saldo_fiado or 0) + valor_final).quantize(Decimal("0.01"))
                if novo_saldo_fiado > Decimal(cliente.limite_fiado or 0):
                    raise ValidationError({"cliente": "O limite de fiado deste cliente foi excedido."})

            for item in itens:
                try:
                    produto = Produto.objects.select_for_update().get(
                        pk=item.produto_id, mercadinho=mercadinho
                    )
                except Produto.DoesNotExist:
                    raise ValidationError({"produto": "Um dos produtos não pertence a este mercadinho."})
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

            if cliente is not None:
                cliente.saldo_fiado = novo_saldo_fiado
                cliente.save(update_fields=["saldo_fiado"])

            venda.total = subtotal
            venda.valor_final = valor_final
            venda.status = "FINALIZADA"
            venda.fiado_pago = venda.forma_pagamento != "FIADO"
            if venda.forma_pagamento == "FIADO":
                venda.vencimento_fiado = timezone.localdate() + timedelta(days=30)
            venda.save(update_fields=[
                "total", "valor_final", "status", "fiado_pago", "vencimento_fiado"
            ])
            registrar_venda(venda)

        return Response(self.get_serializer(venda).data)

    @action(detail=True, methods=["post"])
    def cancelar(self, request, pk=None):
        mercadinho = require_user_mercadinho(request.user)
        with transaction.atomic():
            venda = Venda.objects.filter(mercadinho=mercadinho).select_for_update().get(pk=pk)
            if venda.status == "CANCELADA":
                raise ValidationError("Esta venda já está cancelada.")

            if venda.status == "FINALIZADA":
                cliente = None
                if venda.forma_pagamento == "FIADO" and not venda.fiado_pago:
                    if not venda.cliente_id:
                        raise ValidationError("Venda fiada sem cliente; solicite revisão administrativa.")
                    try:
                        cliente = Cliente.objects.select_for_update().get(
                            pk=venda.cliente_id, mercadinho=mercadinho
                        )
                    except Cliente.DoesNotExist:
                        raise ValidationError("O cliente vinculado não pertence a este mercadinho.")
                    saldo = Decimal(cliente.saldo_fiado or 0)
                    valor = Decimal(venda.valor_final or 0)
                    if saldo < valor:
                        raise ValidationError("O saldo do fiado não permite reverter esta venda com segurança.")
                    cliente.saldo_fiado = (saldo - valor).quantize(Decimal("0.01"))
                    cliente.save(update_fields=["saldo_fiado"])
                    Movimentacao.objects.filter(venda=venda, mercadinho=mercadinho).delete()
                else:
                    EstornoVenda.objects.get_or_create(
                        venda=venda,
                        defaults={
                            "valor": venda.valor_final,
                            "status": "PENDENTE",
                            "solicitado_por": request.user,
                            "observacao": f"Estorno referente ao cancelamento da venda #{venda.pk}.",
                        },
                    )

                for item in venda.itens.select_related("produto").all():
                    try:
                        produto = Produto.objects.select_for_update().get(
                            pk=item.produto_id, mercadinho=mercadinho
                        )
                    except Produto.DoesNotExist:
                        raise ValidationError("Um produto vinculado à venda não pertence a este mercadinho.")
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
