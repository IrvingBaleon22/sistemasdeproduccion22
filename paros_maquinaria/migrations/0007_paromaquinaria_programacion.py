import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('paros_maquinaria', '0006_cargar_catalogo_paros'),
        ('programa_produccion', '0007_registroproduccion_captura'),
    ]

    operations = [
        migrations.AddField(
            model_name='paromaquinaria', name='programacion',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='paros', to='programa_produccion.programacionproduccion',
                                    help_text='Programación de producción desde la que se capturó el paro'),
        ),
    ]
