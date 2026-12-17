from django.db import migrations


def backfill(apps, schema_editor):
    """Se existir um único mercadinho, associa a ele os produtos sem mercado."""
    Mercadinho = apps.get_model("core", "Mercadinho")
    Produto = apps.get_model("produtos", "Produto")
    if Mercadinho.objects.count() == 1:
        Produto.objects.filter(mercadinho__isnull=True).update(mercadinho=Mercadinho.objects.first())


class Migration(migrations.Migration):

    dependencies = [('produtos', '0003_produto_mercadinho_and_more')]

    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
