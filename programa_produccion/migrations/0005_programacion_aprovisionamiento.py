from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('aprovisionamiento_materiales', '0004_cargar_catalogo_eep'),
        ('programa_produccion', '0004_registroproduccion'),
    ]

    operations = [
        migrations.AddField(
            model_name='programacionproduccion',
            name='aprovisionamiento',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='programaciones_produccion',
                to='aprovisionamiento_materiales.aprovisionamientomateriales',
            ),
        ),
    ]
