# Cambios V3.45

## 1. Pedidos — Lote automático
Formato: `AAMMDD` (fecha de creación de la ODF) + `N.º de ODF` (mín. 2 dígitos) + `N.º de pedido` (5 dígitos).
Ejemplo: 30/09/2026 + ODF T-0001/26 + pedido BB23697 = `2609300123697`.
Los lotes ya existentes no se modifican.

## 2. Aprovisionamiento de materiales
- Cada material tiene un campo **Lote** en su fila (lista de lotes con existencia + captura libre). Vacío = PEPS.
- El botón de etiqueta sigue permitiendo repartir un material entre varios lotes.
- Sin restricciones: ya no se bloquea por existencia insuficiente, lote sin existencia, ni por cantidades faltantes al liberar la ODF. Se descuenta lo que exista y el lote/cantidad capturados quedan registrados.

## 3. Programa de producción — Scrap
Al pulsar "Guardar scrap": hasta 30 kg → "Revisa y confirma"; más de 30 kg → aviso "¿Estás seguro? Revisa bien antes de registrar". Cancelar no guarda.
