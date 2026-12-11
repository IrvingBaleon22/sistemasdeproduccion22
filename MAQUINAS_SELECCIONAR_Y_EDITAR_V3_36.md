# v3.36 — Catálogo de Máquinas: seleccionar y editar

Incluye v3.34 (especificaciones) y v3.35 (códigos de scrap).

- Casilla por máquina y casilla en el encabezado para seleccionar todas las visibles; barra con el conteo de seleccionadas.
- Botón **Editar** por máquina (ventana con nombre, tecnología, tipo, operadores STD y trabajo hasta).
- **Modificar seleccionadas**: solo se cambian los campos que se llenan (tecnología, tipo, operadores STD, trabajo hasta) y hay opción para borrar la fecha "Trabajo Hasta".
- Al renombrar una máquina, el nombre también se actualiza en las especificaciones PT que la usan (guardan la máquina como texto).
- No se permiten dos máquinas con el mismo nombre (al editar ni al crear).
- El filtro por tipo ahora sale de los tipos reales (antes tenía CNC/Tornero/Fresadora fijos).
- Se corrigió el CSS de la tabla (reglas de otro módulo desacomodaban las columnas).

Sin migraciones ni cambios de modelos.
