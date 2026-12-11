from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('programa_produccion', '0007_registroproduccion_captura'),
    ]

    operations = [
        migrations.AddField(
            model_name='programacionproduccion',
            name='operador_asignado',
            field=models.CharField(blank=True, default='', max_length=100),
        ),
    ]
