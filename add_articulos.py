import os
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
django.setup()

from articulos_microsip.models import ArticuloMicrosip

# Lista de claves a agregar
claves = [
    "ROCI06545152225",
    "OV07520102131RCC",
    "AL500240020",
    "TAFTSN28005212",
    "CASNDO220050",
    "TAROCI451552",
    "SO401241021",
    "TAFTSN28005136",
    "TAROCI45155225",
    "RETTASNDO22005265",
    "TAFTSN280053262",
    "TQ100380021",
    "OV075201022050RCC",
    "POD100580020",
    "AL250240020",
    "TAROCI451552945",
    "TAROCI45155265",
    "ROIN060351521",
    "SO360240021",
    "PR10020104225",
    "TATA380051",
    "ROCI065451521",
    "TQ150380022104",
    "SO775280021",
]

# Agregar cada clave
for clave in claves:
    articulo, created = ArticuloMicrosip.objects.get_or_create(
        clave=clave,
        defaults={'descripcion': f'Artículo {clave}'}
    )
    if created:
        print(f"✓ Creado: {clave}")
    else:
        print(f"• Ya existe: {clave}")

print(f"\nTotal: {len(claves)} claves procesadas")
