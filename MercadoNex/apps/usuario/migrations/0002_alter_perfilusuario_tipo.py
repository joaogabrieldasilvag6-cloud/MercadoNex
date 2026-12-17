from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [('usuario', '0001_initial')]

    operations = [
        migrations.AlterField(
            model_name='perfilusuario',
            name='tipo',
            field=models.CharField(choices=[('ADMINISTRADOR', 'Administrador'), ('GERENTE', 'Gerente'), ('OPERADOR', 'Operador')], default='OPERADOR', max_length=20),
        ),
    ]
