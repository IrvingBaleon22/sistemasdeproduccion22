"""Verifica los permisos administrativos y operativos del sistema.

Uso:
    python verificar_permisos_usuarios.py

No modifica datos. Sirve para comprobar que las cuentas admin pueden
administrar usuarios/permisos y que Ignacia conserva su perfil operativo.
"""
import os
import sys

import django

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
django.setup()

from django.contrib.auth.models import User  # noqa: E402


def main():
    print('=== VERIFICACION DE USUARIOS Y PERMISOS ===')
    for username in ('admin', 'administrador', 'Ignacia'):
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            print(f'{username}: NO EXISTE')
            continue

        print(f'\nUsuario: {user.username}')
        print(f'  activo={user.is_active} staff={user.is_staff} superusuario={user.is_superuser}')
        print(f'  grupos={list(user.groups.values_list("name", flat=True))}')
        print(f'  permisos directos={user.user_permissions.count()}')

        if username == 'Ignacia':
            for app in ('paros_maquinaria', 'escrap', 'programa_produccion'):
                perms = sorted(
                    p.split('.', 1)[1]
                    for p in user.get_all_permissions()
                    if p.startswith(app + '.')
                )
                print(f'  {app}: {perms}')

    print('\nAdministracion de usuarios: reservada a superusuarios.')
    print('Las cuentas admin y administrador deben aparecer con superusuario=True.')


if __name__ == '__main__':
    main()
