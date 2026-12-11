from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('programa_produccion', '0006_alter_programacionproduccion_options'),
    ]

    operations = [
        migrations.AddField(model_name='registroproduccion', name='hora_inicio',
                            field=models.TimeField(blank=True, null=True)),
        migrations.AddField(model_name='registroproduccion', name='hora_termino',
                            field=models.TimeField(blank=True, null=True)),
        migrations.AddField(model_name='registroproduccion', name='horas_trabajadas',
                            field=models.DecimalField(decimal_places=2, default=0, max_digits=6)),
    ]
