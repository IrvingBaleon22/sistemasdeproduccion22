# Cambios V3.43 — Aprovisionamiento, Log y Estado de Máquinas

## Aprovisionamiento de materiales
- El porcentaje de material ya no se llena automáticamente desde la explosión EEP; inicia en 0 y queda a captura manual.
- Se conserva `porcentaje_resina` como dato técnico de la fuente, separado del porcentaje editable del aprovisionamiento.
- Los lotes asignados se descuentan del inventario al guardar el aprovisionamiento, incluso cuando el documento queda Pendiente.
- Al editar un aprovisionamiento se restituyen primero los consumos anteriores y se aplica el nuevo consumo, evitando dobles descuentos.
- Un mismo material puede surtirse desde varios lotes distintos.
- El selector de lotes muestra la disponibilidad restante durante la captura y valida que no se solicite más de lo disponible.

## Log
Se agregaron filtros por:
- SKU / Clave PT
- Máquina
- Clave de material
- además de los filtros existentes por lote, ODF/pedido y fechas.

El listado muestra también SKU y máquina para facilitar trazabilidad.

## Dashboard — Estado operativo de máquinas
- Una programación vigente para la fecha actual se considera operativa aunque todavía no tenga una captura de producción.
- Un paro abierto tiene prioridad y mantiene la máquina como inactiva con su causa/justificación.
- Las tarjetas activas incluyen acceso para editar la programación y para ver/capturar producción.
- Las tarjetas inactivas permiten gestionar el paro o entrar al módulo de máquinas/programación cuando no existe un paro abierto.

## Verificación
- `aprovisionamiento_materiales/views.py`: compilación Python correcta.
- `sistema_almacen/operacion.py`: compilación Python correcta.
- `manage.py check` no pudo ejecutarse en este entorno porque Django no está instalado en el intérprete disponible.
