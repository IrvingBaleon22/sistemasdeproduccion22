# v3.24 - Corrección selector ODF liberada

## Problema
El backend sí construía `aprovisionamientos_disponibles`, pero no lo enviaba al contexto de `programa_produccion/index.html`. Por eso el selector **ODF liberada por Aprovisionamiento** aparecía vacío aunque existiera una ODF con aprovisionamiento completo.

## Corrección
Se agregó `aprovisionamientos_disponibles` al contexto de la vista `programa_produccion.index`.

El selector mostrará las ODF que cumplan:
- aprovisionamiento `completo=True`;
- `estado='completo'`;
- pedido asociado;
- todavía no tienen una programación.

No se requiere una migración de base de datos para este cambio.
