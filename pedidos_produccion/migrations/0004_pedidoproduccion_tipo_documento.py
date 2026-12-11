from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('pedidos_produccion', '0003_pedidoproduccion_folio'),
    ]

    operations = [
        migrations.AddField(
            model_name='pedidoproduccion',
            name='tipo_documento',
            field=models.CharField(
                choices=[('odf', 'ODF'), ('muestras', 'Muestras')],
                db_index=True,
                default='odf',
                help_text='Tipo de folio: ODF o Muestras',
                max_length=20,
            ),
        ),
    ]
