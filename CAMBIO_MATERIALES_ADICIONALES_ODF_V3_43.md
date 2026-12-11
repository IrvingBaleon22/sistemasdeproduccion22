# Cambio: materiales adicionales en Aprovisionamiento / ODF

- En **Aprovisionamiento de Materiales > Materiales Requeridos** se agregó el botón **Agregar material**.
- Permite buscar cualquier artículo del catálogo Microsip por clave o descripción.
- El usuario puede capturar cantidad requerida, porcentaje manual y cantidad a aprovisionar.
- El renglón se agrega a la lista `materiales` del aprovisionamiento actual y se guarda mediante el mismo endpoint existente.
- No se modifica la explosión EEP ni la configuración global del PT.
- Al guardar, el material queda como `MaterialAprovisionado` relacionado con la ODF.
- La plantilla de impresión ya recorre todos los `MaterialAprovisionado`, por lo que el material adicional aparece automáticamente en la ODF impresa.
- Si se marca el aprovisionamiento como completo, la cantidad aprovisionada del material adicional también participa en el descuento por lote/PEPS existente.
