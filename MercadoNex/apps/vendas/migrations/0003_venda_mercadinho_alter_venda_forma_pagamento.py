import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0004_remove_venda_cliente_remove_estoque_mercadinho_and_more'),
        ('vendas', '0002_venda_data_pagamento_fiado_venda_fiado_pago_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='venda',
            name='mercadinho',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='vendas', to='core.mercadinho'),
        ),
        migrations.AlterField(
            model_name='venda',
            name='forma_pagamento',
            field=models.CharField(blank=True, choices=[('DINHEIRO', 'Dinheiro'), ('PIX', 'Pix'), ('DEBITO', 'Débito'), ('CREDITO', 'Crédito'), ('CARTAO', 'Cartão'), ('FIADO', 'Fiado')], max_length=20),
        ),
    ]
