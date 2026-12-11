# V3.46 — ODF (Requerimiento de materiales): logo y letra más grande

- Logo de Everest en el encabezado (`static/img/logo_everest.png`) en lugar de la "E" de texto.
- Letra más grande en pantalla y en impresión (antes en impresión la tabla salía a ~7.5 px).
- Se reducen las filas vacías de la tabla de 5 a 3 para que, con la letra mayor, la ODF siga cabiendo en UNA hoja (verificado en oficio, carta y A4 horizontal).
- Corrección: la regla de papel `13in 8.5in landscape` era inválida y el navegador la ignoraba; ahora es `13in 8.5in` (horizontal). Aplicado en imprimir, hoja de arranque, control de producción y selector de papel de "Ver/imprimir los 2 documentos".
- No requiere migraciones.

## Incluye también (integrado en el mismo sistema)
- Módulo Moldes: eliminar, editar y actualizar (ver `CAMBIOS_MOLDES_ELIMINAR_ACTUALIZAR_V3_45.md`).
