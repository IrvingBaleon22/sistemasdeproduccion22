# Corrección de hora en Aprovisionamiento

- Zona horaria Django configurada en `America/Mexico_City`.
- Se mantiene `USE_TZ=True`, por lo que los DateTime siguen almacenándose correctamente en UTC.
- La impresión del aprovisionamiento convierte explícitamente `fecha_creacion` a hora local antes de mostrarla.
- El formato visual utilizado es `dd/mm/aaaa HH:MM` (24 horas).
- Los logs y demás plantillas que usan el filtro Django `date` se benefician de la misma zona horaria configurada.
