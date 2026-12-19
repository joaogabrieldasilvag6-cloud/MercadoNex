from django.db import migrations, models
import django.db.models.deletion


def associar_se_unico(apps, schema_editor):
    Mercadinho = apps.get_model("core", "Mercadinho")
    Compra = apps.get_model("compras", "Compra")
    mercados = list(Mercadinho.objects.order_by("pk").values_list("pk", flat=True)[:2])
    if len(mercados) == 1:
        Compra.objects.filter(mercadinho__isnull=True).update(mercadinho_id=mercados[0])


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0004_remove_venda_cliente_remove_estoque_mercadinho_and_more"),
        ("compras", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="compra",
            name="mercadinho",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="compras", to="core.mercadinho"),
        ),
        migrations.RunPython(associar_se_unico, migrations.RunPython.noop),
    ]
