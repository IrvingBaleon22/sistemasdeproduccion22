# Corrección: "Existencia total insuficiente para 2020039" (cantidades en Pza)

**Causa:** al interpretar cantidades de artículos en piezas (Pza), el punto decimal se tomaba como
separador de miles. El requerimiento de la bolsa 2020039 es 1.827 Pza; se convertía a 1827 y se
comparaba contra la existencia real (800.276), por eso fallaba al guardar/liberar. El mismo efecto
alteraba otras cantidades (29.000 -> 29000, 1.7 -> 17).

**Cambios**
- `aprovisionamiento_materiales/views.py` -> `_decimal_cantidad`: los números JSON (int/float) se usan tal cual;
  en texto el punto es siempre decimal; en piezas solo una coma con 3 dígitos (1,827) se toma como miles.
- `templates/aprovisionamiento_materiales/index.html` -> `parseCantidadLocal`: misma regla.
- `aprovisionamiento_materiales/tests.py`: pruebas de regresión.

Si algún aprovisionamiento ya guardado tiene cantidades en Pza multiplicadas por 1000, ábrelo,
revisa los renglones en piezas y vuelve a guardar.

## Ajuste: "Cantidad a producir" solo enteros
El campo Cantidad a producir (piezas del pedido) ya no admite comas ni puntos: solo dígitos
(pegar "10,000" o "10.000" queda como 10000). Los renglones de material en Pza conservan decimales (1.827).
