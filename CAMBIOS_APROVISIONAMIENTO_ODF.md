# Cambios de Aprovisionamiento de Materiales y control de ODF

## Implementado

- El aprovisionamiento muestra una sola fila por artículo y permite elegir uno o varios lotes reales de existencias.
- Cada lote se identifica por su ID de base de datos, además de número de lote, almacén, fecha de ingreso y existencia disponible. Esto distingue lotes con el mismo número en almacenes diferentes.
- Las cantidades por lote se validan en el servidor. No se aceptan lotes inexistentes, materiales cruzados, cantidades superiores a la existencia ni diferencias entre la suma de lotes y el total aprovisionado.
- Guardar un aprovisionamiento en borrador conserva las asignaciones de lote sin descontar existencias.
- La liberación de ODF y el descuento de materiales quedan reservados al superusuario administrador. La operación se ejecuta dentro de una transacción para revertir todos los cambios si falta existencia.
- Se registra el usuario creador de las nuevas ODF.
- El creador puede editar sus propias ODF; el administrador puede editar cualquier ODF. Los demás usuarios no pueden editar ODF ajenas.
- La edición/eliminación de aprovisionamientos queda limitada al creador de la ODF o al administrador. Una ODF ya liberada solo puede modificarse por el administrador.
- Las asignaciones de lote guardan también la relación al registro exacto de existencia.

## Migraciones nuevas

- `pedidos_produccion.0008_pedidoproduccion_creado_por`
- `aprovisionamiento_materiales.0008_materialloteasignado_lote`

## Aplicación en una instalación existente

1. Detener el servidor.
2. Realizar una copia de seguridad de `db.sqlite3`.
3. Activar el entorno virtual del proyecto.
4. Ejecutar `python manage.py migrate`.
5. Ejecutar `python manage.py check`.
6. Iniciar el servidor y probar primero con un usuario creador y después con el superusuario administrador.

Las migraciones agregan campos opcionales y no eliminan tablas ni registros. Las ODF históricas quedan con `creado_por` vacío porque la versión anterior no guardaba de forma fiable ese dato; por seguridad, esas ODF antiguas solo podrán modificarse por el administrador hasta que se asigne su creador real.

## Validación realizada en esta entrega

- Compilación sintáctica de los módulos Python modificados.
- Validación sintáctica de los bloques JavaScript de la plantilla.
- Verificación de que la base de datos original incluida en el ZIP no fue modificada.

No se pudo ejecutar `manage.py check` ni las migraciones en este entorno de construcción porque Django no está instalado aquí. Deben ejecutarse en el entorno virtual de la instalación.
