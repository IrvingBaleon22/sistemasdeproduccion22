# V3.45 — Módulo Moldes: eliminar, editar y actualizar

- **Eliminar**: botón en cada fila con ventana de confirmación. Solo por POST. Si el molde está en especificaciones de producto, estas NO se borran: conservan la clave como texto y pierden solo el enlace al catálogo (el aviso lo indica antes de confirmar).
- **Actualizar**: ventana rápida desde la lista para entradas, salidas, existencia, ubicación, status y observaciones (valida enteros no negativos). Conserva los filtros activos al volver.
- **Editar**: sin cambios de pantalla; ahora, si se cambia la CLAVE, se actualiza el texto `molde` de las especificaciones enlazadas para que no queden desfasadas.
- Pruebas nuevas en `moldes/tests.py`.
- No requiere migraciones.
