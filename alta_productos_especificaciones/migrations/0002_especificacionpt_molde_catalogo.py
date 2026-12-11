from django.db import migrations, models
import django.db.models.deletion


def enlazar_moldes_existentes(apps, schema_editor):
    EspecificacionPT = apps.get_model('alta_productos_especificaciones', 'EspecificacionPT')
    Molde = apps.get_model('moldes', 'Molde')
    claves = {m.clave: m.id for m in Molde.objects.all()}
    for esp in EspecificacionPT.objects.exclude(molde='').iterator():
        molde_id = claves.get((esp.molde or '').strip())
        if molde_id:
            EspecificacionPT.objects.filter(pk=esp.pk).update(molde_catalogo_id=molde_id)


class Migration(migrations.Migration):
    dependencies = [
        ('alta_productos_especificaciones', '0001_initial'),
        ('moldes', '0002_cargar_catalogo'),
    ]
    operations = [
        migrations.AddField(
            model_name='especificacionpt',
            name='molde_catalogo',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='especificaciones',
                to='moldes.molde',
                verbose_name='Molde del catálogo',
            ),
        ),
        migrations.RunPython(enlazar_moldes_existentes, migrations.RunPython.noop),
    ]
