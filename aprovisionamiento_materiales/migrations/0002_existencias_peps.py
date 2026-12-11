from django.db import migrations, models # pyright: ignore[reportMissingModuleSource]
import django.db.models.deletion # pyright: ignore[reportMissingModuleSource]
import django.utils.timezone # pyright: ignore[reportMissingModuleSource]


class Migration(migrations.Migration):
    dependencies = [('aprovisionamiento_materiales', '0001_initial')]
    operations = [
        migrations.CreateModel(
            name='LoteExistencia',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('numero_lote', models.CharField(max_length=100, verbose_name='Lote')),
                ('fecha_caducidad', models.DateField(blank=True, null=True, verbose_name='Caducidad')),
                ('existencia', models.DecimalField(decimal_places=3, default=0, max_digits=14, verbose_name='Existencia')),
                ('almacen', models.CharField(blank=True, max_length=150, verbose_name='Almacén')),
                ('fecha_ingreso', models.DateTimeField(default=django.utils.timezone.now, verbose_name='Fecha de ingreso')),
                ('articulo', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='lotes_existencia', to='articulos_microsip.articulomicrosip')),
            ],
            options={'ordering': ['fecha_ingreso', 'id'], 'verbose_name': 'Lote de Existencia', 'verbose_name_plural': 'Lotes de Existencias'},
        ),
        migrations.CreateModel(
            name='ConsumoLote',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('cantidad', models.DecimalField(decimal_places=3, max_digits=14, verbose_name='Cantidad consumida')),
                ('fecha', models.DateTimeField(default=django.utils.timezone.now)),
                ('lote', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='consumos', to='aprovisionamiento_materiales.loteexistencia')),
                ('material', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='consumos_lotes', to='aprovisionamiento_materiales.materialaprovisionado')),
            ],
            options={'ordering': ['fecha', 'id'], 'verbose_name': 'Consumo de Lote', 'verbose_name_plural': 'Consumos de Lotes'},
        ),
    ]
