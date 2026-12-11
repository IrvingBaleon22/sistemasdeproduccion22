from django.db import migrations, models
import django.db.models.deletion
from django.utils import timezone


class Migration(migrations.Migration):
    dependencies = [
        ('programa_produccion', '0003_turnoproduccion'),
    ]

    operations = [
        migrations.CreateModel(
            name='RegistroProduccion',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha', models.DateField(default=timezone.now)),
                ('turno', models.CharField(choices=[('turno1', 'Turno 1 (Matutino)'), ('turno2', 'Turno 2 (Vespertino)'), ('turno3', 'Turno 3 (Nocturno)')], max_length=10)),
                ('cantidad', models.PositiveIntegerField(default=0)),
                ('operador', models.CharField(blank=True, max_length=100)),
                ('notas', models.TextField(blank=True, default='')),
                ('fecha_registro', models.DateTimeField(auto_now_add=True)),
                ('fecha_actualizada', models.DateTimeField(auto_now=True)),
                ('programacion', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='registros_produccion', to='programa_produccion.programacionproduccion')),
            ],
            options={'ordering': ['-fecha', '-id'], 'verbose_name': 'Registro de Producción', 'verbose_name_plural': 'Registros de Producción'},
        ),
    ]
