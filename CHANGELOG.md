# v3.32 — Independencia Existencias/Lotes vs Alta de Productos PT

- Corregida la sincronización de lotes para que no cree `ProductoPT` ni `EspecificacionPT`.
- Alta de Productos PT ahora muestra únicamente Productos PT registrados explícitamente.
- Se evita que artículos de inventario cargados desde lotes aparezcan automáticamente en Alta de Productos PT.
- Se mantiene intacta la gestión PEPS de `LoteExistencia` y `ConsumoLote`.


## v3.30 — Corrección Tiempo de Soplo en ODF
- La especificación técnica de una ODF ahora se resuelve por **Clave PT + Máquina asignada**.
- Se evita seleccionar arbitrariamente la primera especificación cuando una PT tiene varias máquinas.
- El AJAX de especificación devuelve `tiempo_soplado`.
- La impresión de Aprovisionamiento/ODF muestra el Tiempo de Soplo correspondiente a la máquina.
- `obtener_pedido` usa la misma resolución y devuelve `tiempo_soplado`.
- Validado con `compileall` y con datos reales de la BD incluida.


## v3.28 — Control de acceso real por módulo
- Los usuarios normales ya no tienen acceso global por el simple hecho de autenticarse.
- El superadministrador conserva acceso total.
- Se agregó middleware centralizado de permisos por `app_label`.
- `/admin/` queda reservado al superadministrador; `is_staff` no equivale a acceso total.
- El menú lateral oculta automáticamente los módulos para los que el usuario no tiene permisos.
- Se mantiene la administración de usuarios exclusivamente para el superadministrador.

# CHANGELOG — Sistema de Producción Everest

## v3.26 — UX / Reportes / Usuarios / Power BI
- Botón global **Inicio** en módulos autenticados.
- Exportación Excel por módulo mediante `openpyxl`.
- Centro de reportes `/reportes/`.
- API JSON para Power BI con token de entorno.
- Administración de usuarios para `admin`/`staff`.
- Registros operativos compartidos entre usuarios autenticados; no se filtran por creador.
- Footer de login y aplicación actualizado a © 2026 IBN SOLUTIONS SOFTWARE.
- Mejoras globales de UX/UI: toolbar, botones contextuales, responsive, foco accesible.
- Documentación técnica/operativa completa.
- Se reforzó el acceso autenticado del Programa de Producción, Clientes, Máquinas, Artículos y Paros.
