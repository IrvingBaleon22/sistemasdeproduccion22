from django.db import migrations

# Catálogo inicial de códigos de scrap (categoría Envase).
CODIGOS_ENVASE = [
    ('A', 'DESENTRADO DE PARISON'),
    ('B', 'DEFORMACION DE BASE'),
    ('C', 'MAL REBABEO'),
    ('E', 'CUERPO OVALADO'),
    ('F', 'CUERPO NO HOMOGENEO'),
    ('G', 'FUERA DE TONO'),
    ('H', 'BURBUJAS'),
    ('I', 'CON ACEITE'),
    ('J', 'PUNTOS NEGROS'),
    ('K', 'CABELLOS'),
    ('L', 'PERFORADA'),
    ('M', 'MATERIAL INADECUADO'),
    ('U', 'RAYADAS'),
    ('V', 'FLASH'),
    ('W', 'OPACAS O MANCHADAS'),
    ('X', 'CUERDAS BARRIDAS'),
    ('Y', 'MALTRATADAS'),
    ('Z', 'INCOMPLETAS'),
    ('CJK', 'MAL REBABEO/PUNTOS NEGROS/'),
    ('JK', 'PUNTOS NEGROS Y CABELLO'),
    ('JKZ', 'PUNTOS'),
    ('JL', 'PUNTO NEGRO/ PERFORADA'),
]


def cargar(apps, schema_editor):
    CodigoScrap = apps.get_model('escrap', 'CodigoScrap')
    for codigo, descripcion in CODIGOS_ENVASE:
        CodigoScrap.objects.get_or_create(
            categoria='Envase', codigo=codigo, defaults={'descripcion': descripcion}
        )


def quitar(apps, schema_editor):
    apps.get_model('escrap', 'CodigoScrap').objects.filter(
        categoria='Envase', codigo__in=[c for c, _ in CODIGOS_ENVASE]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [('escrap', '0003_codigoscrap_catalogo')]
    operations = [migrations.RunPython(cargar, quitar)]
