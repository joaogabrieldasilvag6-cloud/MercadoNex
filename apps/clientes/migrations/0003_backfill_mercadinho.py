from django.db import migrations


def backfill(apps, schema_editor):
    """Se existir um único mercadinho, associa a ele os clientes sem mercado."""
    Mercadinho = apps.get_model("core", "Mercadinho")
    Cliente = apps.get_model("clientes", "Cliente")
    if Mercadinho.objects.count() == 1:
        Cliente.objects.filter(mercadinho__isnull=True).update(mercadinho=Mercadinho.objects.first())


class Migration(migrations.Migration):

    dependencies = [('clientes', '0002_cliente_mercadinho_and_more')]

    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
