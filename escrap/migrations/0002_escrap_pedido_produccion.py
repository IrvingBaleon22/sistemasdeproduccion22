from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('escrap', '0001_initial'),
        ('pedidos_produccion', '0003_pedidoproduccion_folio'),
    ]

    operations = [
        migrations.AddField(
            model_name='escrap',
            name='pedido_produccion',
            field=models.ForeignKey(
                blank=True,
                help_text='Orden de producción (ODF) donde se generó el scrap.',
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='escraps',
                to='pedidos_produccion.pedidoproduccion',
                verbose_name='ODF de origen',
            ),
        ),
    ]
