import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('financeiro', '0001_initial'),
        ('vendas', '0003_venda_mercadinho_alter_venda_forma_pagamento'),
    ]

    operations = [
        migrations.AddField(
            model_name='movimentacao',
            name='venda',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='movimentacoes_financeiras', to='vendas.venda'),
        ),
    ]
