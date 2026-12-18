from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class SessaoCaixa(models.Model):
    """Um turno de caixa: da abertura ao fechamento, com conferência do dinheiro."""

    class Status(models.TextChoices):
        ABERTO = "ABERTO", "Aberto"
        FECHADO = "FECHADO", "Fechado"

    mercadinho = models.ForeignKey(
        "core.Mercadinho", on_delete=models.CASCADE, related_name="sessoes_caixa"
    )
    aberto_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="caixas_abertos",
    )
    fechado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="caixas_fechados",
    )
    aberto_em = models.DateTimeField(default=timezone.now)
    fechado_em = models.DateTimeField(null=True, blank=True)
    valor_abertura = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    valor_esperado = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    valor_contado = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    diferenca = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ABERTO)
    observacao = models.TextField(blank=True)

    class Meta:
        ordering = ["-aberto_em", "-id"]
        verbose_name = "Sessão de caixa"
        verbose_name_plural = "Sessões de caixa"
        constraints = [
            models.UniqueConstraint(
                fields=["mercadinho"],
                condition=Q(status="ABERTO"),
                name="uniq_caixa_aberto_por_mercado",
            ),
        ]

    def __str__(self):
        return f"Caixa #{self.pk} — {self.get_status_display()}"


class MovimentoCaixa(models.Model):
    """Sangria (retirada de dinheiro) ou suprimento (reforço de troco) no caixa."""

    class Tipo(models.TextChoices):
        SANGRIA = "SANGRIA", "Sangria"
        SUPRIMENTO = "SUPRIMENTO", "Suprimento"

    sessao = models.ForeignKey(SessaoCaixa, on_delete=models.CASCADE, related_name="movimentos")
    tipo = models.CharField(max_length=12, choices=Tipo.choices)
    valor = models.DecimalField(max_digits=10, decimal_places=2)
    motivo = models.CharField(max_length=200)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="movimentos_caixa",
    )
    criado_em = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["criado_em", "id"]

    def __str__(self):
        return f"{self.get_tipo_display()} R$ {self.valor}"
