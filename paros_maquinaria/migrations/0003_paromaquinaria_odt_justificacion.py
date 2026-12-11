# Generated manually for the ODT validation and justification workflow.
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):
    dependencies = [
        ('pedidos_produccion', '0003_pedidoproduccion_folio'),
        ('paros_maquinaria', '0002_alter_paromaquinaria_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='paromaquinaria',
            name='odt',
            field=models.CharField(blank=True, help_text='ODT de origen o referencia', max_length=50),
        ),
        migrations.AddField(
            model_name='paromaquinaria',
            name='odt_validada',
            field=models.BooleanField(default=False, help_text='Indica si la ODT fue encontrada en las órdenes registradas'),
        ),
        migrations.AddField(
            model_name='paromaquinaria',
            name='pedido_produccion',
            field=models.ForeignKey(blank=True, help_text='Orden de producción encontrada al validar la ODT', null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='paros_maquinaria', to='pedidos_produccion.pedidoproduccion'),
        ),
        migrations.AddField(
            model_name='paromaquinaria',
            name='fecha_validacion',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='paromaquinaria',
            name='justificacion_paro',
            field=models.TextField(blank=True, help_text='Justificación del paro y relación con la ODT'),
        ),
    ]
