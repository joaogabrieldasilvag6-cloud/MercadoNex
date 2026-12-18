
from rest_framework import serializers
from .models import Produto


class ProdutoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Produto
        fields = [
            "id",
            "nome",
            "categoria",
            "descricao",
            "codigo",
            "marca",
            "preco_venda",
            "preco_custo",
            "quantidade",
            "validade",
            "fornecedor",
            "status",
            "destaque",
            "data_cadastro",
            "data_atualizacao",
            "imagem",
        ]

        read_only_fields = [
            "id",
            "data_cadastro",
            "data_atualizacao",
        ]
