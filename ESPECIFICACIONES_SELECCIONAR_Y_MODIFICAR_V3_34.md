# v3.34 — Alta de Productos PT: seleccionar y modificar especificaciones

Archivos modificados: `alta_productos_especificaciones/views.py` y `templates/alta_productos_especificaciones/index.html` (sin migraciones ni cambios de modelos).

- Las especificaciones de cada PT se muestran en una tabla (Máquina, Color, Molde, Ciclo, Cav., Peso, Peso ±, Estado) con botón **Editar**.
- Casilla por especificación y casilla "seleccionar todas" por producto; barra con el conteo de seleccionadas.
- **Modificar seleccionadas**: ventana donde solo se cambian los campos que se llenan (acción `bulk_edit_especificaciones`). Un valor numérico inválido cancela todo el cambio.
- En el formulario de edición hay un selector para cambiar entre las especificaciones del mismo producto; la fila en edición se resalta.
- Si un filtro oculta un producto, sus especificaciones se desmarcan solas.
