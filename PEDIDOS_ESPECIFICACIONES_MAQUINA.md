# Pedidos de Producción — especificaciones por máquina

En Pedidos de Producción, al seleccionar una Clave PT y una Máquina, el sistema consulta `EspecificacionPT` y llena automáticamente:

- Ciclo ← `Ciclo`
- Cavidad ← `Cavidad`
- Peso ← `Peso`
- Tipo/Máquina ← nombre de la máquina seleccionada

La búsqueda primero intenta una coincidencia de máquina exacta sin distinguir mayúsculas/minúsculas y después normaliza espacios/guiones. Si una PT tiene una sola especificación y no hay una fila específica para la máquina, se usa esa única especificación. Si hay varias y ninguna corresponde a la máquina seleccionada, no se inventan valores.

La misma regla se aplica al crear y editar pedidos, y el formulario también lo valida en el servidor para evitar guardar valores técnicos inconsistentes.
