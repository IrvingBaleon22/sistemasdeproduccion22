# V3.44 — Descuento automático de inventario y gráficos en Excel

## Aprovisionamiento de materiales (aprovisionamiento_materiales/views.py)
- Cada vez que se guarda un aprovisionamiento (Pendiente o Completo) el material se descuenta
  automáticamente de `LoteExistencia` (lotes elegidos o PEPS) y se actualiza `ArticuloMicrosip.stock`.
  Antes solo descontaba al marcarlo Completo, lo que contradecía lo documentado en V3.43.
- Editar: se restituye lo consumido antes y se vuelve a descontar (sin doble descuento).
- Liberar ODF: si ya se descontó al guardar (mismo total) no descuenta otra vez; si difiere, restituye y recalcula.
- Eliminar: ahora devuelve al inventario lo que el aprovisionamiento había descontado (antes se perdía).
- Nuevo helper `_restituir_consumos()`. Todo dentro de transacción: si falta existencia se revierte.
- Nota: un borrador con cantidad a aprovisionar y sin existencia suficiente ya no se puede guardar.

## Reportes (sistema_almacen/reportes.py)
- Todos los Excel incluyen una hoja **Gráficos** con gráficos nativos de Excel (barras, pastel y líneas)
  y sus tablas resumen (Top 10, por estado, por mes, etc.).
- Nuevo reporte **Consumos por Lote** (`/reportes/excel/consumos/`): cada descuento automático, con lote,
  ODF, cantidad y existencia restante. También disponible en la API de Power BI.
