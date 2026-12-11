# V3.42 – Mejora UX/UI y layout responsivo

## Problema raíz corregido
- `<main>` usaba `col-lg-10 ms-sm-auto`; `ms-sm-auto` es `!important` en Bootstrap y anulaba el
  `margin-left` del sidebar fijo, por lo que el menú se montaba sobre la información.
- El sidebar tenía `d-none` y en móvil/tablet nunca podía abrirse.
- `.table tbody tr::before` (barrita de hover) se interpretaba como una celda fantasma y desfasaba
  el cuerpo de las tablas una columna respecto al encabezado (visible en "Máquinas inactivas").

## Archivos modificados
- `templates/sistema_almacen/base.html`: estructura del shell, clases de `<main>`/sidebar, JS del menú.
- `templates/sistema_almacen/home.html`: nuevo tablero "Estado operativo de máquinas".
- `static/css/ui_pro.css` (nuevo): layout, sidebar, tablas, tarjetas y tablero de máquinas.

## Comportamiento
- Escritorio (>= 992 px): menú fijo colapsable; el contenido siempre empieza donde termina el menú.
  El estado colapsado se recuerda (localStorage).
- Tablet/móvil (< 992 px): el menú es un cajón con fondo oscuro; se cierra con el fondo, con Esc
  o al elegir un módulo.
- Tablero de máquinas: tarjetas con máquina, tipo, estado/motivo, pedido, ODF/ODT, producto,
  avance y justificación completa; búsqueda y filtros Todas / Activas / Inactivas.
- No se modificó ninguna vista, modelo, URL ni la lógica de negocio.
