#!/usr/bin/env python
"""Configura la estructura de roles solicitada:

    2 superadministradores  -> acceso total (is_superuser=True)
    2 supervisores          -> grupo "Supervisores" (ver/agregar/editar en todos los módulos)
    2 usuarios normales     -> grupo "Usuarios" (ver/agregar en los módulos operativos)

Es idempotente: se puede ejecutar varias veces sin duplicar grupos ni permisos.

USO:
    python configurar_roles.py

Antes de ejecutarlo en producción, revisa el diccionario ROLES más abajo y
ajusta los usernames/roles/contraseñas a tu caso real. Los usuarios nuevos
se crean con una contraseña temporal que DEBEN cambiar en su primer inicio
de sesión (o edítala tú mismo desde Usuarios > Editar antes de entregarla).
"""
import os
import sys

import django

sys.path.insert(0, os.path.dirname(__file__))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'sistema_almacen.settings')
django.setup()

from django.db.models import Q  # noqa: E402
from django.contrib.auth.models import User, Group, Permission  # noqa: E402


# App labels de los módulos "operativos" del sistema (excluye auth/admin).
MODULOS_OPERATIVOS = [
    'pedidos_produccion', 'aprovisionamiento_materiales', 'programa_produccion',
    'paros_maquinaria', 'escrap', 'alta_productos_especificaciones',
    'articulos_microsip', 'clientes', 'maquinas', 'moldes',
]
# Módulos "puerta" que solo exponen un permiso de acceso (sin CRUD real).
MODULOS_PUERTA = ['asistente_ia', 'informes_powerbi']


def permisos_supervisor():
    """Ver + agregar + editar en todo (sin eliminar), más acceso a IA/BI."""
    acciones = Q(codename__startswith='view_') | Q(codename__startswith='add_') | Q(codename__startswith='change_')
    qs = Permission.objects.filter(acciones, content_type__app_label__in=MODULOS_OPERATIVOS)
    puerta = Permission.objects.filter(
        content_type__app_label__in=MODULOS_PUERTA,
        codename__startswith='acceso_',
    )
    return list(qs) + list(puerta)


def permisos_usuario():
    """Ver + agregar en los módulos operativos (sin editar/eliminar ni IA/BI)."""
    acciones = Q(codename__startswith='view_') | Q(codename__startswith='add_')
    return list(Permission.objects.filter(acciones, content_type__app_label__in=MODULOS_OPERATIVOS))


def get_or_create_grupo(nombre, permisos):
    grupo, creado = Group.objects.get_or_create(name=nombre)
    grupo.permissions.set(permisos)  # idempotente: reemplaza con el set correcto
    print(f"{'Creado' if creado else 'Actualizado'} grupo '{nombre}' con {len(permisos)} permisos.")
    return grupo


# ---------------------------------------------------------------------------
# MAPEO CONFIRMADO PARA ESTE SISTEMA (2 superadmin / 2 supervisor / 2 usuario).
# NOTA: Ignacia se administra exclusivamente desde 'Usuarios > Editar' y
# no se incluye en este mapa para que este script no sobrescriba sus permisos
# personalizados (Paros, Escrap y Programa de Producción + solo lectura).
# 'accion': 'superadmin' | 'supervisor' | 'usuario'
# 'password' solo se usa si el usuario se crea desde cero (no existe aún);
# a los usuarios que YA existen (administrador, admin, JOSE, josue) este
# script NUNCA les toca la contraseña, solo el rol/grupo.
#
# IMPORTANTE: 'usuario_operativo1' y 'usuario_operativo2' son cuentas NUEVAS
# que este script va a crear. Cambia el username/email antes de correrlo si
# ya sabes el nombre real de esas 2 personas; si no, créalas así y luego
# renómbralas/asígnales su contraseña definitiva desde Usuarios > Editar.
# ---------------------------------------------------------------------------
ROLES = [
    {'username': 'administrador',      'accion': 'superadmin'},
    {'username': 'admin',              'accion': 'superadmin'},
    {'username': 'JOSE',               'accion': 'supervisor'},
    {'username': 'josue',              'accion': 'supervisor'},
    {'username': 'usuario_operativo1', 'accion': 'usuario', 'password': 'CambiaEsto123!', 'email': ''},
    {'username': 'usuario_operativo2', 'accion': 'usuario', 'password': 'CambiaEsto123!', 'email': ''},
]


def main():
    grupo_supervisores = get_or_create_grupo('Supervisores', permisos_supervisor())
    grupo_usuarios = get_or_create_grupo('Usuarios', permisos_usuario())

    for r in ROLES:
        username = r['username']
        accion = r['accion']
        user, creado = User.objects.get_or_create(
            username=username,
            defaults={'email': r.get('email', '')},
        )
        if creado:
            user.set_password(r.get('password', 'CambiaEsto123!'))
            print(f"Usuario '{username}' creado con contraseña temporal.")

        # Limpiamos grupos previos para que el rol quede consistente.
        user.groups.clear()

        if accion == 'superadmin':
            user.is_superuser = True
            user.is_staff = True
            user.is_active = True
        elif accion == 'supervisor':
            user.is_superuser = False
            user.is_staff = False
            user.is_active = True
            user.groups.add(grupo_supervisores)
        elif accion == 'usuario':
            user.is_superuser = False
            user.is_staff = False
            user.is_active = True
            user.groups.add(grupo_usuarios)

        user.save()
        print(f"-> {username}: rol={accion}, is_superuser={user.is_superuser}, "
              f"grupos={list(user.groups.values_list('name', flat=True))}")

    print("\nListo. Revisa 'Usuarios' en la aplicación para asignar permisos")
    print("individuales adicionales por usuario si algún caso lo requiere.")

    # Verificación final: solo deben quedar 2 superadministradores.
    supers = list(User.objects.filter(is_superuser=True).values_list('username', flat=True))
    print(f"\nSuperadministradores actuales ({len(supers)}): {supers}")
    if len(supers) != 2:
        print("ATENCIÓN: se esperaban exactamente 2 superadministradores. "
              "Revisa manualmente si hay otras cuentas con 'Administrador total' marcado.")


if __name__ == '__main__':
    main()
