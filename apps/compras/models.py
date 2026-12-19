from django.conf import settings
from django.db import models


class Compra(models.Model):
    STATUS = [
        ("ABERTA", "Aberta"),
        ("FINALIZADA", "Finalizada"),
        ("CANCELADA", "Cancelada"),
    ]

    mercadinho = models.ForeignKey("core.Mercadinho", on_delete=models.SET_NULL, null=True, blank=True, related_name="compras")
    fornecedor = models.CharField(max_length=100)
    observacao = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS, default="ABERTA")
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="compras_criadas"
    )
    data_criacao = models.DateTimeField(auto_now_add=True)
    data_finalizacao = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-data_criacao", "-id"]

    def __str__(self):
        return f"Compra #{self.pk}"


class ItemCompra(models.Model):
    compra = models.ForeignKey(Compra, on_delete=models.CASCADE, related_name="itens")
    produto = models.ForeignKey("produtos.Produto", on_delete=models.PROTECT)
    quantidade = models.PositiveIntegerField()
    preco_unitario = models.DecimalField(max_digits=10, decimal_places=2)
    subtotal = models.DecimalField(max_digits=12, decimal_places=2)

    def __str__(self):
        return f"{self.produto.nome} ({self.quantidade})"
