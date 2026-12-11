import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from clientes.models import Cliente

# Lista de clientes a agregar
clientes = [
    "GUADALUPE VEGA CARMONA",
    "CALIMOON S.A DE C.V.",
    "ELECTRODOS INFRA S.A DE C.V.",
    "CROMHER DE MEXICO, S.A DE C.V.",
    "LABORATORIOS ANTEII, S.A. DE C.V.",
    "LABORATORIOS VOAM, S.A DE C.V",
    "STOCK",
    "GENOMMA LABORATORIES MEXICO",
    "PRODUCTOS CIENTIFICOS SA DE CV",
    "MUESTRAS",
    "MARGEN AROMA Y DESARROLLO",
    "SELFIE",
    "PHARMAKOSS RAMBAL",
    "SUPRACARE",
    "DIBICO",
    "NAREZO CHAVEZ RAFEL",
    "JESHUA MOLDS",
    "JESHUA MOLDS",
    "LABORATORIOS NEFERTITI DE COSTA RICA S.A. DE C.V.",
    "AAA COSMETICA, S.A. DE C.V.",
    "INNOVARE R. & D.",
    "MANUEL YEXUANNI FLORES SAYAVEDRA",
    "MANUEL YEXUANNI FLORES SAYAVEDRA",
    "NADURTHA",
    "STOCK (GENOMMA)",
    "MEDICINAS Y MEDICAMENTOS NACIONALES",
    "GRUPO MANUFACTURERO DE MATERIALES ELECTORALES Y COMERCIALES (GRUMMEC)",
]

print("Agregando clientes a la base de datos...")

for nombre in clientes:
    # Verificar si ya existe
    if not Cliente.objects.filter(nombre=nombre).exists():
        Cliente.objects.create(nombre=nombre)
        print(f"✓ Creado: {nombre}")
    else:
        print(f"⚠ Ya existe: {nombre}")

print(f"\nTotal de clientes en la base de datos: {Cliente.objects.count()}")
print("Proceso completado.")
