from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('paros_maquinaria', '0004_paromaquinaria_maquina'),
    ]

    operations = [
        migrations.CreateModel(
            name='CatalogoParo',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('codigo', models.PositiveIntegerField(help_text='Código del motivo de paro', unique=True)),
                ('titulo', models.CharField(help_text='Título / motivo del paro', max_length=150)),
                ('categoria', models.CharField(help_text='Planeado, Rutinario o Inesperado', max_length=50)),
                ('area', models.CharField(help_text='Área responsable', max_length=100)),
                ('activo', models.BooleanField(default=True)),
            ],
            options={
                'verbose_name': 'Motivo de paro',
                'verbose_name_plural': 'Catálogo de motivos de paro',
                'ordering': ['codigo'],
            },
        ),
        migrations.AlterField(
            model_name='paromaquinaria',
            name='codigo',
            field=models.CharField(max_length=20),
        ),
        migrations.AddField(
            model_name='paromaquinaria',
            name='motivo',
            field=models.ForeignKey(blank=True, help_text='Motivo del paro según el catálogo', null=True, on_delete=django.db.models.deletion.PROTECT, related_name='paros', to='paros_maquinaria.catalogoparo'),
        ),
        migrations.AlterModelOptions(
            name='paromaquinaria',
            options={'ordering': ['-fecha', '-id'], 'verbose_name': 'Paro de Maquinaria', 'verbose_name_plural': 'Paros de Maquinaria'},
        ),
    ]
