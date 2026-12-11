import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
django.setup()

from paros_maquinaria.models import ParoMaquinaria

paros_data = [
    {'codigo': 'P001', 'categoria': 'Mantenimiento', 'area': 'Inyección', 'descripcion': 'Mantenimiento preventivo'},
    {'codigo': 'P002', 'categoria': 'Falla Eléctrica', 'area': 'Inyección', 'descripcion': 'Corto circuito en motor'},
    {'codigo': 'P003', 'categoria': 'Falla Mecánica', 'area': 'Extrusión', 'descripcion': 'Desgaste de engranajes'},
    {'codigo': 'P004', 'categoria': 'Ajuste', 'area': 'Inyección', 'descripcion': 'Calibración de temperatura'},
    {'codigo': 'P005', 'categoria': 'Limpieza', 'area': 'General', 'descripcion': 'Limpieza de área de trabajo'},
]

print("Agregando paros de maquinaria...")

for paro_data in paros_data:
    paro, created = ParoMaquinaria.objects.get_or_create(
        codigo=paro_data['codigo'],
        defaults={
            'categoria': paro_data['categoria'],
            'area': paro_data['area'],
            'descripcion': paro_data['descripcion']
        }
    )
    if created:
        print(f"✓ Creado: {paro.codigo} - {paro.categoria} ({paro.area})")
    else:
        print(f"• Ya existe: {paro.codigo}")

print(f"\nTotal: {ParoMaquinaria.objects.count()} paros en la base de datos")
