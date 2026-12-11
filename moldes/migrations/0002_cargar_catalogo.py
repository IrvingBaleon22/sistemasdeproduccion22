from django.db import migrations


def cargar_moldes(apps, schema_editor):
    Molde = apps.get_model('moldes', 'Molde')
    from moldes.catalogo_moldes import MOLDES_CATALOGO
    for row in MOLDES_CATALOGO:
        Molde.objects.update_or_create(
            clave=row['clave'],
            defaults={
                'familia': row['familia'],
                'unidad_medida': row['unidad_medida'],
                'descripcion': row['descripcion'],
                'entradas': row['entradas'],
                'salidas': row['salidas'],
                'existencia': row['existencia'],
                'ubicacion': row['ubicacion'],
                'status': row['status'],
                'observaciones': row['observaciones'],
            },
        )


def revertir_moldes(apps, schema_editor):
    apps.get_model('moldes', 'Molde').objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [('moldes', '0001_initial')]
    operations = [migrations.RunPython(cargar_moldes, revertir_moldes)]
