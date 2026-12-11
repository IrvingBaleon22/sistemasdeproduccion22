"""Carga usuarios y roles iniciales SOLO si la base de datos no tiene usuarios.

Se ejecuta en cada deploy (build.sh) pero es idempotente: si ya existen
usuarios, no toca nada, así no pisa contraseñas ni cambios hechos en producción.
"""
import os
import sys

import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
django.setup()

from django.contrib.auth.models import User  # noqa: E402
from django.core.management import call_command  # noqa: E402

if User.objects.exists():
    print('Ya existen usuarios; no se carga usuarios_roles.json.')
else:
    ruta = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'usuarios_roles.json')
    call_command('loaddata', ruta)
    print(f'Usuarios cargados: {User.objects.count()}')
