#!/usr/bin/env python
import os
import sys
import django

# Add the sistema_almacen directory to the path
sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')

# Setup Django
django.setup()

from django.contrib.auth.models import User

# Create superuser if not exists
username = 'admin'
email = 'admin@everest.com'

if not User.objects.filter(username=username).exists():
    User.objects.create_superuser(
        username=username,
        email=email,
        password='admin123'
    )
    print(f'Superusuario creado: {username} / admin123')
else:
    print(f'El usuario {username} ya existe.')

# Also create a regular user
regular_username = 'operador'
if not User.objects.filter(username=regular_username).exists():
    User.objects.create_user(
        username=regular_username,
        email='operador@everest.com',
        password='operador123'
    )
    print(f'Usuario operador creado: {regular_username} / operador123')
else:
    print(f'El usuario {regular_username} ya existe.')

print('\n=== USUARIOS DISPONIBLES ===')
for user in User.objects.all():
    print(f'- {user.username} (email: {user.email}, staff: {user.is_staff}, superuser: {user.is_superuser})')

