from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name='Molde',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('clave', models.CharField(max_length=100, unique=True, verbose_name='Clave')),
                ('familia', models.CharField(blank=True, max_length=100, verbose_name='Familia')),
                ('unidad_medida', models.CharField(blank=True, max_length=50, verbose_name='UM')),
                ('descripcion', models.CharField(blank=True, max_length=500, verbose_name='Descripción')),
                ('entradas', models.IntegerField(default=0, verbose_name='Entradas')),
                ('salidas', models.IntegerField(default=0, verbose_name='Salidas')),
                ('existencia', models.IntegerField(default=0, verbose_name='Existencia')),
                ('ubicacion', models.CharField(blank=True, max_length=200, verbose_name='Ubicación')),
                ('status', models.CharField(blank=True, max_length=50, verbose_name='Status')),
                ('observaciones', models.TextField(blank=True, verbose_name='Observaciones')),
                ('fecha_actualizacion', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Molde',
                'verbose_name_plural': 'Moldes',
                'ordering': ['familia', 'clave'],
            },
        ),
    ]
