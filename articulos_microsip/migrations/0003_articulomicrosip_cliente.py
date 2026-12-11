from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('articulos_microsip', '0002_alter_articulomicrosip_options_and_more'),
        ('clientes', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='articulomicrosip',
            name='cliente',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='articulos_pt',
                verbose_name='Cliente asignado',
                to='clientes.cliente',
            ),
        ),
    ]
