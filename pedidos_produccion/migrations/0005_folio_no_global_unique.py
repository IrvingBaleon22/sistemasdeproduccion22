from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pedidos_produccion', '0004_pedidoproduccion_tipo_documento')]
    operations = [
        migrations.AlterField(
            model_name='pedidoproduccion',
            name='folio',
            field=models.IntegerField(blank=True, help_text='Folio consecutivo interno usado para generar ODF y Lote automáticamente', null=True),
        ),
    ]
