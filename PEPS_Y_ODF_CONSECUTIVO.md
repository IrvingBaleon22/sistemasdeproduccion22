# ODF consecutiva y existencias PEPS

## ODF
Las ODF se generan automáticamente en formato `T-####/AA`: la primera ODF del año/catálogo es `T-0001/26`, después `T-0002/26`, etc. El campo es de solo lectura en la captura. Las ODF existentes no se modifican.

## Microsip Existencias PEPS
El archivo de existencias conserva cada fila como lote persistente con:
- Clave
- Lote
- Caducidad
- Existencia
- Almacén
- Fecha de ingreso al sistema

Al guardar un aprovisionamiento, el sistema descuenta automáticamente la cantidad aprovisionada de los lotes disponibles en orden PEPS (fecha de ingreso más antigua; caducidad e ID como desempates). Si una cantidad requiere varios lotes, se registra cada consumo para mantener trazabilidad.

La existencia acumulada de Artículos Microsip se actualiza con la suma de los lotes restantes. Si se edita un aprovisionamiento existente, primero se devuelve su consumo anterior y después se vuelve a aplicar PEPS, evitando descuentos duplicados. Si no existe suficiente inventario, toda la operación se revierte y se muestra el faltante.
