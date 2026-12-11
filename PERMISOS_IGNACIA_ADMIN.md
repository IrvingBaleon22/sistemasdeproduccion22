# Política de permisos

## Ignacia

Puede modificar únicamente:
- Paros de Maquinaria
- Escrap
- Programa de Producción

Puede consultar, imprimir/exportar, pero no modificar, el resto de módulos disponibles para su cuenta.

## Administradores

`admin` y `administrador` son superadministradores. Conservan acceso total y pueden administrar usuarios desde **Usuarios**: crear, editar, activar/desactivar, asignar grupos y asignar permisos individuales.

La pantalla de usuarios usa los permisos reales de Django, por lo que los cambios hechos por un administrador se aplican al control de acceso del backend.
