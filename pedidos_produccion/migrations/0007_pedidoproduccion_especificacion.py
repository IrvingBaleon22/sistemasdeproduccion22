from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('pedidos_produccion', '0006_pedidoproduccion_tiempo_soplado'),
        ('alta_productos_especificaciones', '0005_normalizar_valores_numericos'),
    ]

    operations = [
        migrations.AddField(
            model_name='pedidoproduccion',
            name='especificacion',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='pedidos',
                to='alta_productos_especificaciones.especificacionpt',
                verbose_name='Especificación elegida',
            ),
        ),
    ]
