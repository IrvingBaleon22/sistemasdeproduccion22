# EEP V2.5 — Edición integral de pedidos y conciliación PEPS

## Cambios
- El creador del pedido y los usuarios que ya tienen permiso de edición pueden editar un pedido incluso después de liberar materiales. No se amplían permisos de otros usuarios.
- Cuando cambia Clave PT, cliente o cantidad de una ODF liberada, la edición y la conciliación de inventario se ejecutan en una sola transacción.
- Se restituyen los consumos activos a los lotes originales, se recalculan los materiales desde la lista PT + cliente y se vuelve a consumir por PEPS.
- Se conservan los materiales manuales capturados; los materiales del BOM que dejan de aplicar quedan con cantidad cero, sin borrar el registro.
- Si no existe inventario suficiente para el nuevo requerimiento, la transacción completa se revierte: no se guarda la edición ni se modifica el saldo final.
- Los movimientos ConsumoLote anteriores no se eliminan. Se agrega `revertido` para distinguir movimientos restituidos de consumos vigentes.
- Los cambios del pedido y el resultado de la conciliación quedan registrados en ODFHistorialCambio y LogAprovisionamiento.
- Cuando existen varias liberaciones completas históricas, se conserva el documento y log; la más reciente se mantiene activa y las anteriores quedan canceladas para evitar doble consumo.

## Migración
Ejecutar en el entorno de la aplicación:

```bash
python manage.py migrate
python manage.py check
```

La nueva migración es `aprovisionamiento_materiales.0011_consumolote_revertido`.

## Respaldo y preservación
1. Detener el servidor.
2. Copiar `db.sqlite3` a un respaldo con fecha.
3. Instalar los archivos del proyecto sin sustituir la base de datos real.
4. Ejecutar las migraciones.
5. Verificar pedidos, ODF, usuarios, permisos, lotes y existencias antes de reanudar la operación.

No ejecutar scripts de limpieza ni reemplazar la base de datos con la que acompaña al ZIP.

## Alcance de la conciliación
La conciliación automática se activa cuando una ODF ya liberada cambia Clave PT, cliente o cantidad. Cambios de notas, fechas u otros campos que no alteran el BOM no provocan movimientos PEPS.
