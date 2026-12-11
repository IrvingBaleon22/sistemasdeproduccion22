from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('aprovisionamiento_materiales', '0006_alter_requerimientomaterialpt_clave_material_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='materialaprovisionado',
            name='numero_lote',
            field=models.CharField(blank=True, help_text='Número de lote (o lotes separados por coma)', max_length=255),
        ),
        migrations.CreateModel(
            name='MaterialLoteAsignado',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('numero_lote', models.CharField(help_text='Número de lote', max_length=100)),
                ('cantidad', models.DecimalField(decimal_places=3, default=0, help_text='Cantidad tomada de este lote', max_digits=14)),
                ('material', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='lotes_asignados', to='aprovisionamiento_materiales.materialaprovisionado')),
            ],
            options={
                'verbose_name': 'Lote asignado a material',
                'verbose_name_plural': 'Lotes asignados a materiales',
                'ordering': ['id'],
            },
        ),
    ]
