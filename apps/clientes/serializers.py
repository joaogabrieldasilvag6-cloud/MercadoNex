from rest_framework import serializers
from .models import Cliente


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = [
            "id",
            "nome",
            "endereco",
            "telefone",
            "email",
            "cpf",
            "saldo_fiado",
            "limite_fiado",
            "ativo_fiado",
            "data_cadastro",
        ]

        read_only_fields = [
            "id",
            "saldo_fiado",
            "data_cadastro",
        ]
