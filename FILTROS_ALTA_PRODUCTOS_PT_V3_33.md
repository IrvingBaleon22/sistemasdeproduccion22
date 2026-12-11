# v3.33 — Alta de Productos PT: búsqueda, filtros y scroll

Archivo modificado: `templates/alta_productos_especificaciones/index.html` (solo plantilla; no hay cambios en views, modelos ni migraciones).

- Buscador por clave, descripción, grupo, máquina, color, molde y línea (varias palabras = todas deben coincidir; ignora acentos y mayúsculas).
- Filtros por UM, Grupo y "con / sin especificación". Los valores de UM y Grupo se generan solos con lo que hay en la tabla.
- Contador "Mostrando X de N" y botón Limpiar.
- Tabla con scroll vertical (65 % de la altura de la pantalla) y encabezado fijo.
- La tabla de especificaciones importadas del CSV también tiene scroll y responde al buscador.
- El filtro se conserva al entrar a "Especificar"/"Editar" y volver.

## Correcciones del aprovisionamiento incluidas en v3.33
- Cantidad requerida ya no sale en 0: resina = kilos x %, master/pigmento = kilos x gr/kilo, caja = piezas / piezas por empaque (redondeo hacia arriba), bolsa = bolsas x peso por bolsa. Bolsas/cajas "REC" (recuperadas) quedan en 0 para no duplicar.
- Kilos = piezas x (peso + tolerancia) / 1000 (41,000 x 31 g = 1,271 kg, igual que el sistema anterior).
- Peso ±: se toma de la columna Peso_pieza del CSV cuando Peso ± está en 0 (30.5 ± 0.50).
- Tiempo de mezclado: se lee del texto "3 minutos" y se propone en Notas para molino.
- Porcentaje de resina: 1.0 de la lista EEP se muestra como 100 %.
- Lote nuevo: aammdd + consecutivo + folio (260921...), como el sistema anterior. Los lotes ya generados no cambian.

## Pedidos de Producción: elegir la especificación de la máquina
- Al elegir Clave PT + Máquina se listan TODAS las especificaciones de esa máquina para el PT (molde, ciclo, cavidades, peso, color). Si hay una sola se aplica sola; si hay varias aparece un selector y al cambiarlo se cargan Ciclo, Cavidad, Peso y Tiempo de Soplo.
- La elegida se guarda en el pedido (campo nuevo `especificacion`, migración `0007_pedidoproduccion_especificacion`) y se usa después en Aprovisionamiento, Orden de fabricación y Formato de control, para que ya no cambie de valores entre pantallas.
- Al editar un pedido se conserva la especificación guardada. El servidor valida que la elegida pertenezca al PT y a la máquina; si no, usa la primera.
- Después de descomprimir hay que correr `python manage.py migrate`.

## Elegir especificación también en Aprovisionamiento + tiempo de mezclado
- Al seleccionar un pedido cuya máquina tiene varias especificaciones para la PT aparece el selector "Especificación de la máquina" (debajo de T. Mezclado). Al elegir se guarda en el pedido y se recalculan peso, kilos, mezclado y materiales.
- Si no se ha elegido, se avisa en pantalla y en la impresión (ya no se toma la primera en silencio).
- La impresión toma el tiempo de mezclado del aprovisionamiento y, si es 0, el de la especificación ("3 minutos"); "Notas para molino" usa el mismo texto si está vacío.
- El % de resina se imprime como 100 (antes 100.00 y se partía en dos renglones).

## Impresión
- La columna Cantidad Entregada se imprime vacía (se llena a mano); ya no imprime lo capturado en pantalla.

## Corrección: error add_especificacion=None
- PT importados del CSV sin artículo en Microsip generaban el enlace ?add_especificacion=None (ValueError). Ahora usan ?add_producto=<id> y se pueden agregar/editar especificaciones sin artículo maestro. Los enlaces inválidos se ignoran.

- Corrección: se restauró la variable edit_especificacion_id que se perdió en el arreglo anterior (NameError al abrir el módulo).
