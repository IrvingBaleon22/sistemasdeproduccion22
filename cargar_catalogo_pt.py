"""Carga/actualiza las 399 Claves PT y su cliente asignado."""
import os
import sys
import django # pyright: ignore[reportMissingModuleSource]

BASE_DIR = os.path.dirname(__file__)
sys.path.insert(0, BASE_DIR)
sys.path.insert(0, os.path.join(BASE_DIR, 'sistema_almacen'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
django.setup()

from clientes.models import Cliente
from articulos_microsip.models import ArticuloMicrosip
from catalogo_pt import PT_ROWS

for clave, descripcion, cliente_nombre in PT_ROWS:
    cliente, _ = Cliente.objects.get_or_create(
        nombre=cliente_nombre,
        defaults={'clasificacion': 'C'},
    )
    ArticuloMicrosip.objects.update_or_create(
        clave=clave,
        defaults={
            'descripcion': descripcion,
            'unidad_medida': 'Pza',
            'grupo': 'componente',
            'cliente': cliente,
        },
    )

print(f'OK: {len(PT_ROWS)} Claves PT cargadas/actualizadas.')
