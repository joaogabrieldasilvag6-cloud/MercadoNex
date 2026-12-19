from decimal import Decimal
from rest_framework import serializers
from .models import Compra, ItemCompra


class ItemCompraAPISerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemCompra
        fields = ["id", "produto", "quantidade", "preco_unitario", "subtotal"]
        read_only_fields = ["id", "subtotal"]

    def validate_quantidade(self, value):
        if value <= 0:
            raise serializers.ValidationError("A quantidade deve ser maior que zero.")
        return value

    def create(self, validated_data):
        validated_data["subtotal"] = (
            Decimal(validated_data["quantidade"]) * validated_data["preco_unitario"]
        )
        return super().create(validated_data)


class CompraAPISerializer(serializers.ModelSerializer):
    itens = ItemCompraAPISerializer(many=True, required=False)

    class Meta:
        model = Compra
        fields = [
            "id", "mercadinho", "fornecedor", "observacao", "status", "total",
            "criado_por", "data_criacao", "data_finalizacao", "itens",
        ]
        read_only_fields = [
            "id", "mercadinho", "status", "total", "criado_por",
            "data_criacao", "data_finalizacao",
        ]

    def create(self, validated_data):
        itens_data = validated_data.pop("itens", [])
        compra = Compra.objects.create(**validated_data)
        total = Decimal("0.00")
        for item in itens_data:
            quantidade = item["quantidade"]
            preco = item["preco_unitario"]
            registro = ItemCompra.objects.create(
                compra=compra,
                subtotal=Decimal(quantidade) * preco,
                **item,
            )
            total += registro.subtotal
        compra.total = total
        compra.save(update_fields=["total"])
        return compra

    def update(self, instance, validated_data):
        if instance.status != "ABERTA":
            raise serializers.ValidationError("Somente compras abertas podem ser editadas.")
        itens_data = validated_data.pop("itens", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if itens_data is not None:
            instance.itens.all().delete()
            total = Decimal("0.00")
            for item in itens_data:
                registro = ItemCompra.objects.create(
                    compra=instance,
                    subtotal=Decimal(item["quantidade"]) * item["preco_unitario"],
                    **item,
                )
                total += registro.subtotal
            instance.total = total
        instance.save()
        return instance
