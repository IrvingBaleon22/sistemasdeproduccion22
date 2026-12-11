# Control de accesos por módulo — v3.28

## Regla de seguridad
- El **superadministrador (`is_superuser`)** tiene acceso a todos los módulos.
- Un usuario normal **no obtiene acceso a ningún módulo operativo por el solo hecho de iniciar sesión**.
- Un usuario normal puede entrar únicamente a los módulos para los que tenga al menos un permiso Django del `app_label` correspondiente, ya sea por grupo/rol o por permiso individual.
- `is_staff` **no concede acceso a los módulos** y tampoco permite entrar al panel `/admin/`; este último queda reservado al superadministrador.
- Inicio, perfil y autenticación permanecen disponibles para usuarios autenticados.

## Módulos protegidos
Pedidos de Producción, Aprovisionamiento, Paros de Maquinaria, Programa de Producción, Alta de Productos y Especificaciones, Máquinas, Moldes, Artículos Microsip, Clientes, Escrap, Asistente IA, Informes Power BI y Centro de Reportes.

## Administración
La pantalla **Usuarios** queda visible y accesible únicamente para el superadministrador. Desde ahí puede crear/editar usuarios, asignar grupos y permisos individuales y activar/desactivar cuentas.

## Importante
El control se aplica en el backend mediante middleware; ocultar botones del menú no es la única protección. Si un usuario intenta escribir manualmente la URL de un módulo no autorizado, Django devuelve `403 PermissionDenied`.
