from django.db import migrations
from django.utils import timezone

FORMAS = {
    "DINHEIRO": "Dinheiro", "PIX": "Pix", "DEBITO": "Débito",
    "CREDITO": "Crédito", "CARTAO": "Cartão", "FIADO": "Fiado",
}


def backfill(apps, schema_editor):
    """Cria lançamentos para vendas antigas e associa registros órfãos ao único mercado existente."""
    Venda = apps.get_model("vendas", "Venda")
    Movimentacao = apps.get_model("financeiro", "Movimentacao")
    Mercadinho = apps.get_model("core", "Mercadinho")

    unico = None
    if Mercadinho.objects.count() == 1:
        unico = Mercadinho.objects.first()
        Venda.objects.filter(mercadinho__isnull=True).update(mercadinho=unico)
        Movimentacao.objects.filter(mercadinho__isnull=True).update(mercadinho=unico)

    ja_lancadas = set(
        Movimentacao.objects.filter(venda__isnull=False).values_list("venda_id", flat=True)
    )
    for venda in Venda.objects.filter(status="FINALIZADA").select_related("cliente"):
        if venda.pk in ja_lancadas:
            continue
        fiado = venda.forma_pagamento == "FIADO"
        pago = (not fiado) or venda.fiado_pago
        if not fiado:
            data = timezone.localtime(venda.data).date()
        elif venda.fiado_pago and venda.data_pagamento_fiado:
            data = timezone.localtime(venda.data_pagamento_fiado).date()
        else:
            data = timezone.localtime(venda.data).date()

        if pago:
            status = "PAGA"
        elif venda.vencimento_fiado and venda.vencimento_fiado < timezone.localdate():
            status = "ATRASADA"
        else:
            status = "A_VENCER"

        descricao = f"Venda #{venda.pk}"
        if venda.cliente_id:
            descricao += f" — {venda.cliente.nome}"

        Movimentacao.objects.create(
            mercadinho=venda.mercadinho,
            venda=venda,
            tipo="ENTRADA",
            descricao=descricao[:150],
            categoria="Vendas",
            valor=venda.valor_final,
            data=data,
            data_vencimento=venda.vencimento_fiado if fiado else None,
            forma_pagamento=FORMAS.get(venda.forma_pagamento, ""),
            status=status,
            referencia=f"Venda #{venda.pk}",
        )


class Migration(migrations.Migration):

    dependencies = [
        ('financeiro', '0002_movimentacao_venda'),
    ]

    operations = [
        migrations.RunPython(backfill, migrations.RunPython.noop),
    ]
