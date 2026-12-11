# Corrección V2.5 — Aprovisionamiento por lotes y liberación ODF

## Problema corregido

Al liberar una ODF, el backend exigía que cada lote seleccionado cubriera por sí solo toda la cantidad asignada. Si el lote seleccionado tenía menos existencia, la liberación se rechazaba aunque otros lotes del mismo artículo pudieran completar la cantidad.

## Comportamiento nuevo

1. Se respetan los lotes seleccionados por el usuario y se consume de ellos hasta donde alcance su existencia real.
2. Si queda un faltante, se completa automáticamente con los demás lotes del mismo artículo siguiendo PEPS (fecha de ingreso, caducidad e ID).
3. Se registra un `ConsumoLote` por cada lote realmente utilizado.
4. Se actualiza la existencia del lote y el stock acumulado del artículo.
5. Si la suma de todos los lotes no alcanza, se rechaza la liberación. La transacción revierte todos los descuentos; no se generan existencias negativas ni consumos parciales.
6. El documento guarda los números de todos los lotes realmente utilizados.
7. El selector de lotes muestra la existencia total combinada y advierte cuando no cubre la cantidad requerida.

## Validación

- Se agregó una prueba de regresión para el caso de un lote seleccionado insuficiente que debe completarse con PEPS.
- Se agregó una prueba para confirmar que, si la existencia total no alcanza, la operación revierte los descuentos.
- Se ejecutó `py_compile` sobre los archivos Python del proyecto sin errores de sintaxis.
- No fue posible ejecutar `manage.py check` ni las pruebas Django en este entorno porque Django no está instalado aquí.

## Importante: migraciones pendientes detectadas en la base incluida

La base `db.sqlite3` se conserva sin modificaciones. Al compararla con el código del proyecto, aparecen pendientes estas migraciones:

- `aprovisionamiento_materiales`: `0008_materialloteasignado_lote`, `0009_logaccion_devolver`, `0010_datos_odf_editables`.
- `pedidos_produccion`: `0008_pedidoproduccion_creado_por`, `0009_odfhistorialcambio`.

Antes de iniciar el sistema actualizado, realiza una copia de seguridad de `db.sqlite3` y ejecuta desde la carpeta que contiene `manage.py`:

```bash
python manage.py migrate
python manage.py check
python manage.py test aprovisionamiento_materiales
```

Estas migraciones agregan campos/tablas y no contienen operaciones para borrar usuarios, pedidos, existencias o registros. No ejecutar `clear_all_data.py`, `clear_all_data` ni `INSTALAR_DESDE_CERO.bat` sobre la base real.
