from decimal import Decimal
from rest_framework import serializers
from apps.produtos.models import Produto
from .models import Venda, ItemVenda


class ItemVendaAPISerializer(serializers.ModelSerializer):
    produto_nome = serializers.CharField(source="produto.nome", read_only=True)

    class Meta:
        model = ItemVenda
        fields = ["id", "produto", "produto_nome", "quantidade", "preco_unitario", "subtotal"]
        read_only_fields = ["id", "preco_unitario", "subtotal", "produto_nome"]


class VendaAPISerializer(serializers.ModelSerializer):
    itens = ItemVendaAPISerializer(many=True, read_only=True)

    class Meta:
        model = Venda
        fields = [
            "id", "cliente", "data", "status", "forma_pagamento",
            "total", "desconto", "valor_final", "vencimento_fiado",
            "fiado_pago", "data_pagamento_fiado", "itens",
        ]
        read_only_fields = [
            "id", "data", "status", "total", "valor_final",
            "fiado_pago", "data_pagamento_fiado", "itens",
        ]
