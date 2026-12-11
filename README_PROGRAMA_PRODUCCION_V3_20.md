# Programa de Producción v3.20

## Flujo Aprovisionamiento -> ODF -> Programa

- Al guardar un aprovisionamiento como **Completo**, su ODF queda liberada.
- En Programa de Producción aparece automáticamente en **ODF liberada por Aprovisionamiento**.
- Una ODF solo puede programarse una vez.
- La programación conserva la relación con el aprovisionamiento.
- Se cargan automáticamente cantidad, fecha requerida, máquina, cavidades y ciclo cuando existen en el pedido.
- Inicio y término de producción son editables.
- Cada modificación de fechas reordena la tabla.
- Prioridad: fecha requerida ascendente, inicio ascendente, término ascendente y ODF/id como desempate.
- Se valida que término >= inicio.

## Migración

```bash
python manage.py migrate
```
