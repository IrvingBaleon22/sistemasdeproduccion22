# Corrección: registro de Paros de Maquinaria y ODT/ODF

## Problema corregido
El formulario de `paros_maquinaria` obligaba a capturar una ODT y el JavaScript
detenía el envío con `Capture una ODT para validar.`. Esto impedía registrar
paros que no tenían una orden de origen.

## Comportamiento nuevo
- La ODT/ODF de origen es **opcional**.
- Si no se captura ODT/ODF, el paro se registra con `odt_validada=False` y sin
  pedido relacionado. La justificación del paro sigue siendo obligatoria.
- Si se captura una ODT/ODF, el sistema la valida antes de guardar.
- Se aceptan como referencia:
  - ODF (por ejemplo `T-0001/26`)
  - Pedido (`BB00001` o `M00001`)
  - Lote completo
  - Folio numérico cuando existe una única coincidencia
- Se toleran espacios, separadores omitidos y prefijos `ODT`/`ODF`.
- Cuando la referencia es válida se conserva la relación
  `pedido_produccion`, `odt_validada=True` y `fecha_validacion`.
- La interfaz identifica claramente que la referencia es opcional y diferencia
  un paro sin ODT de uno con ODT validada.

## Archivos modificados
- `paros_maquinaria/views.py`
- `paros_maquinaria/templates/paros_maquinaria/index.html`

No se modificó el modelo, por lo que **no se requiere una migración nueva**.

## Verificación
- Todos los archivos Python compilan correctamente con `compileall`.
- El JavaScript embebido del módulo pasa `node --check`.
- El `manage.py check` no pudo ejecutarse en este entorno porque Django no está
  instalado aquí; el ZIP original requiere Django 6.1.x según `requirements.txt`.
