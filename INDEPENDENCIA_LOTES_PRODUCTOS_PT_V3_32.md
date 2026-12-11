# Corrección v3.32 — Independencia entre Existencias/Lotes y Alta de Productos PT

## Problema encontrado

La carga de lotes de Existencias estaba tocando el catálogo técnico de Productos PT por dos vías:

1. `sincronizar_articulos_lotes()` creaba automáticamente `ProductoPT` cuando la fila parecía producto terminado.
2. `Alta de Productos PT` mostraba todos los `ArticuloMicrosip`, aunque no fueran `ProductoPT`.

Por eso artículos cargados desde el archivo de lotes terminaban apareciendo en Alta de Productos PT.

## Corrección

- Existencias/Lotes SOLO crea/actualiza `ArticuloMicrosip` y `LoteExistencia`.
- La carga de lotes NO crea `ProductoPT`.
- La carga de lotes NO crea `EspecificacionPT`.
- Alta de Productos PT muestra únicamente `ProductoPT` registrados explícitamente.
- Las especificaciones continúan perteneciendo exclusivamente a `ProductoPT`.
- Si se solicita especificar un `ArticuloMicrosip` que no está registrado como `ProductoPT`, el sistema no lo crea automáticamente y muestra un aviso.

No se modificó la estructura de inventario PEPS ni el descuento por lotes.
