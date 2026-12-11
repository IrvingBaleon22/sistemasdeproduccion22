# Corrección de generación automática de Lote — V3.43

El módulo **Pedidos de Producción** genera el lote automáticamente y lo liga al pedido.

## Formato

`AAMMDD + CONSECUTIVO_DEL_DÍA + REFERENCIA_DEL_PEDIDO`

Ejemplo solicitado:

- Fecha: 26/09/2026
- Pedido: `BB24467`
- Consecutivo del día: `01`
- Lote generado: **`2609260124467`**

La referencia del pedido se obtiene de sus dígitos: `BB24467` → `24467`. Para pedidos `M00012` se obtiene `00012`.

El campo Lote permanece de solo lectura en la captura y edición; el servidor es la fuente de verdad para su generación. Los lotes existentes no se modifican al actualizar un pedido.
