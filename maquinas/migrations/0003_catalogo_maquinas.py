from django.db import migrations


MAQUINAS = ['LESHAN 01', 'LESHAN 02', 'LESHAN 03', 'LESHAN 04', 'RIVER 01', 'IUISA 02', 'RIVER 03', 'RIVER 04', 'RIVER 05', 'RIVER 06', 'RIVER 09', 'HR-RIVER', 'BEKUM 01', 'BEKUM 03', 'BEKUM 04', 'CMC', 'HAITIAN 01', 'HAITIAN 02', 'HAITIAN 03', 'HAITIAN 04', 'AKOPET 01', 'AKOPET 02', 'BOY']


def cargar_maquinas(apps, schema_editor):
    Maquina = apps.get_model("maquinas", "Maquina")
    for nombre in MAQUINAS:
        Maquina.objects.get_or_create(
            nombre=nombre,
            defaults={
                "tecnologia": "Inyección de Plástico",
                "tipo": "Producción",
                "operadores_std": 1,
            },
        )


def eliminar_catalogo(apps, schema_editor):
    Maquina = apps.get_model("maquinas", "Maquina")
    Maquina.objects.filter(nombre__in=MAQUINAS).delete()


class Migration(migrations.Migration):
    dependencies = [("maquinas", "0002_alter_maquina_options_maquina_fecha_creacion_and_more")]
    operations = [migrations.RunPython(cargar_maquinas, eliminar_catalogo)]
