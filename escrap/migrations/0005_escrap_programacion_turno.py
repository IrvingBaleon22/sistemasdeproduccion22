import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('escrap', '0004_cargar_codigos_scrap'),
        ('programa_produccion', '0007_registroproduccion_captura'),
    ]

    operations = [
        migrations.AddField(
            model_name='escrap', name='programacion',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL,
                                    related_name='escraps', to='programa_produccion.programacionproduccion',
                                    verbose_name='Programación de producción'),
        ),
        migrations.AddField(
            model_name='escrap', name='turno',
            field=models.CharField(blank=True, max_length=10, verbose_name='Turno'),
        ),
    ]
