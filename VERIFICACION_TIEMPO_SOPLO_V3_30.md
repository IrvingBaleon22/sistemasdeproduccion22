# Corrección Tiempo de Soplo — v3.30

## Problema corregido

La ODF buscaba la primera `EspecificacionPT` encontrada por Clave PT. Cuando una PT tiene varias especificaciones para distintas máquinas, esto podía mostrar un Tiempo de Soplo de otra máquina o dejar el valor en 0.

## Corrección

Se creó `alta_productos_especificaciones/services.py` con `obtener_especificacion_pt(clave_pt, maquina)`. La resolución ahora sigue este orden:

1. Clave PT + coincidencia exacta de máquina.
2. Clave PT + máquina normalizada (mayúsculas, espacios y guiones).
3. Si sólo existe una especificación para la PT, se utiliza como respaldo.
4. Si existen varias especificaciones y ninguna corresponde a la máquina, no se inventa el dato.

## Datos que ahora viajan en el AJAX

El endpoint `get_especificacion_maquina` devuelve también `tiempo_soplado`.

## ODF

La vista `imprimir_aprovisionamiento` obtiene la especificación usando la máquina asignada al pedido y expone `tiempo_soplado_impresion` al formato imprimible.

## Ejemplos verificados contra la BD incluida

- ROCI06545152225 + Leshan 02 → 8.40
- OV07520102131RCC + River 04 → 6.00
- AL500240020 + River 07 → 9.00
- TAFTSN28005212 + Haitian 03 → 7.00

También se actualizó `obtener_pedido` para utilizar la misma resolución por PT + máquina y devolver `tiempo_soplado` en su bloque de especificaciones.

## Validación técnica

`python -m compileall` se ejecutó correctamente sobre el proyecto modificado. No se modificó el esquema de la base de datos, por lo que esta corrección no requiere una nueva migración.
