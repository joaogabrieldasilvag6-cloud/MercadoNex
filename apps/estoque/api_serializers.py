from rest_framework import serializers
from .models import MovimentacaoEstoque


class MovimentacaoEstoqueAPISerializer(serializers.ModelSerializer):
    produto_nome = serializers.CharField(source="produto.nome", read_only=True)
    usuario_nome = serializers.CharField(source="usuario.username", read_only=True)

    class Meta:
        model = MovimentacaoEstoque
        fields = [
            "id", "produto", "produto_nome", "venda_id", "tipo",
            "quantidade", "estoque_anterior", "estoque_novo",
            "usuario", "usuario_nome", "observacao", "data_movimentacao",
        ]
        read_only_fields = [
            "id", "estoque_anterior", "estoque_novo", "usuario",
            "data_movimentacao",
        ]
