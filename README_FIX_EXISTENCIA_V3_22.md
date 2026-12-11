# v3.22 - Corrección de guardado de aprovisionamiento e inventario PEPS

## Problema corregido
Al guardar un aprovisionamiento podía aparecer:

`Existencia insuficiente para TARIMA 1. Requerido: 2.000 KG | Disponible: 0.000 KG`

La validación estaba aplicándose siempre y además trataba todos los materiales como KG.

## Cambios
- Un aprovisionamiento **Pendiente/Borrador** se puede guardar aunque todavía no haya inventario PEPS cargado. No descuenta inventario.
- El inventario se descuenta por PEPS únicamente al marcar el aprovisionamiento como **Completo**.
- Si un artículo tiene `ArticuloMicrosip.stock > 0` pero no tiene lotes PEPS, al completar se crea automáticamente un lote técnico `SIN-LOTE-MICROSIP` para conservar trazabilidad.
- Si sí existen lotes PEPS, se respeta exclusivamente la suma de esos lotes; no se inventa disponibilidad adicional.
- El mensaje de insuficiencia utiliza la unidad del artículo (Pza/KG/etc.) en lugar de asumir KG.
- Al editar un aprovisionamiento y cambiarlo de Completo a Pendiente, los consumos previos se devuelven al inventario y se sincroniza el stock acumulado.
- La lista de materiales del pedido muestra la disponibilidad PEPS real cuando existen lotes.
