"""Carga datos maestros mínimos para el sistema.

En particular, carga el catálogo de Claves PT entregado por el usuario y
asigna automáticamente el cliente a cada Clave PT.
"""
import os
import sys
import django

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'sistema_almacen'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
django.setup()

from clientes.models import Cliente
from maquinas.models import Maquina
from articulos_microsip.models import ArticuloMicrosip
from catalogo_pt import PT_ROWS


# No reemplazamos catálogos existentes: solo creamos los faltantes.
if not Cliente.objects.exists():
    Cliente.objects.create(nombre='Cliente Ejemplo')

MAQUINAS_CATALOGO = [
    'LESHAN 01', 'LESHAN 02', 'LESHAN 03', 'LESHAN 04',
    'RIVER 01', 'IUISA 02', 'RIVER 03', 'RIVER 04', 'RIVER 05',
    'RIVER 06', 'RIVER 09', 'HR-RIVER',
    'BEKUM 01', 'BEKUM 03', 'BEKUM 04', 'CMC',
    'HAITIAN 01', 'HAITIAN 02', 'HAITIAN 03', 'HAITIAN 04',
    'AKOPET 01', 'AKOPET 02', 'BOY',
]

for nombre_maquina in MAQUINAS_CATALOGO:
    Maquina.objects.get_or_create(
        nombre=nombre_maquina,
        defaults={'tecnologia': 'Inyección de Plástico', 'tipo': 'Producción', 'operadores_std': 1},
    )

for clave, descripcion, cliente_nombre in PT_ROWS:
    cliente, _ = Cliente.objects.get_or_create(nombre=cliente_nombre, defaults={'clasificacion': 'C'})
    ArticuloMicrosip.objects.update_or_create(
        clave=clave,
        defaults={
            'descripcion': descripcion,
            'unidad_medida': 'Pza',
            'grupo': 'componente',
            'cliente': cliente,
        }
    )

print(f'Catálogo PT cargado: {len(PT_ROWS)} claves con cliente asignado.')
