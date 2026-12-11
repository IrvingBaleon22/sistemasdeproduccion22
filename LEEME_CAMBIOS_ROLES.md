# Cambios aplicados en esta entrega

## Qué se hizo
1. Se corrigió y ejecutó `configurar_roles.py` sobre `db.sqlite3` (la base real del
   sistema). Se creó un respaldo previo: `db.sqlite3.backup_antes_de_roles`.
2. Se creó el grupo **Supervisores** (ver + agregar + editar en todos los módulos
   operativos, sin eliminar, más acceso a Asistente IA / Informes Power BI).
3. Se creó el grupo **Usuarios** (ver + agregar en los módulos operativos).
4. Se dejó la estructura de usuarios así:

| Usuario | Rol | Contraseña |
|---|---|---|
| `administrador` | Superadministrador | la que ya tenía |
| `admin` | Superadministrador | la que ya tenía |
| `JOSE` | Supervisor (se le quitó "Administrador total") | la que ya tenía |
| `josue` | Supervisor (se le quitó "Administrador total") | la que ya tenía |
| `usuario_operativo1` | Usuario normal (cuenta nueva) | `CambiaEsto123!` |
| `usuario_operativo2` | Usuario normal (cuenta nueva) | `CambiaEsto123!` |

## Causa del problema original
Los 4 usuarios existentes tenían marcado **"Administrador total"** (`is_superuser=True`).
Esa casilla anula cualquier grupo o permiso individual que se asigne desde la pantalla
Usuarios (el middleware de `sistema_almacen/access_control.py` deja pasar a todo
usuario con `is_superuser=True` sin revisar permisos). Por eso los cambios de
permisos "no se respetaban": los usuarios seguían entrando a todo porque el
superusuario tiene prioridad absoluta.

## Qué debes hacer ahora
1. **Renombra** `usuario_operativo1` y `usuario_operativo2` con los nombres reales
   de esas 2 personas desde **Usuarios > Editar**, y cámbiales la contraseña
   temporal `CambiaEsto123!` por una definitiva.
2. De aquí en adelante, para restringir a alguien: entra a **Usuarios > Editar**,
   **desmarca "Administrador total"**, asigna el grupo (Supervisores/Usuarios) y,
   si necesitas afinar algo puntual, marca permisos individuales adicionales.
   Mientras "Administrador total" esté marcado, ningún cambio de grupo/permiso
   tendrá efecto visible.
3. Si algo sale mal, puedes restaurar el respaldo: reemplaza `db.sqlite3` por
   `db.sqlite3.backup_antes_de_roles`.

## Script incluido
`configurar_roles.py` es idempotente: puedes volver a correrlo cuando quieras
(por ejemplo, si agregas más usuarios) y no duplicará grupos ni permisos, solo
sincronizará el estado según el diccionario `ROLES` que está al inicio del archivo.

## Administración de usuarios y permisos

El usuario `admin` conserva `is_superuser=True` e `is_staff=True`, por lo que puede entrar a **Usuarios** y:
- crear nuevas cuentas;
- editar usuarios existentes;
- activar/desactivar cuentas;
- asignar grupos/roles;
- asignar o retirar permisos individuales por módulo;
- convertir una cuenta en superadministrador cuando corresponda.

La gestión de usuarios está reservada a superadministradores para evitar que un usuario operativo pueda elevar sus propios privilegios.

**Ignacia** no forma parte del mapa fijo de `configurar_roles.py`; por ello, ejecutar nuevamente ese script no debe reemplazar sus permisos personalizados.
