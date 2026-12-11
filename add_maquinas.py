import os
import sys
import django

# Setup Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
django.setup()

from maquinas.models import Maquina
from datetime import date, timedelta

def add_sample_maquinas():
    """Add sample maquinas to the database"""
    
    nombres = [
        'LESHAN 01', 'LESHAN 02', 'LESHAN 03', 'LESHAN 04',
        'RIVER 01', 'IUISA 02', 'RIVER 03', 'RIVER 04', 'RIVER 05',
        'RIVER 06', 'RIVER 09', 'HR-RIVER',
        'BEKUM 01', 'BEKUM 03', 'BEKUM 04', 'CMC',
        'HAITIAN 01', 'HAITIAN 02', 'HAITIAN 03', 'HAITIAN 04',
        'AKOPET 01', 'AKOPET 02', 'BOY',
    ]
    maquinas_data = [
        {
            'nombre': nombre,
            'tecnologia': 'Inyección de Plástico',
            'tipo': 'Producción',
            'operadores_std': 1,
            'trabajo_hasta': None,
        }
        for nombre in nombres
    ]
    
    created_count = 0
    for maquina_data in maquinas_data:
        maquina, created = Maquina.objects.get_or_create(
            nombre=maquina_data['nombre'],
            defaults=maquina_data
        )
        if created:
            print(f"✓ Created maquina: {maquina.nombre}")
            created_count += 1
        else:
            print(f"  Maquina already exists: {maquina.nombre}")
    
    print(f"\nTotal maquinas created: {created_count}")
    print(f"Total maquinas in database: {Maquina.objects.count()}")

if __name__ == '__main__':
    add_sample_maquinas()
