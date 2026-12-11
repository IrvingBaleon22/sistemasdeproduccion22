# Corrección v3.16 — Autorrelleno de Ciclo, Cavidad y Peso

## Causa encontrada
El selector **Clave PT** de Pedidos de Producción es un `ModelChoiceField` basado en `ArticuloMicrosip`, por lo que `id_clave_pt.value` contiene el **ID numérico del artículo**, no la clave PT alfanumérica del CSV. La interfaz estaba enviando ese ID como si fuera la clave, por lo que la consulta no encontraba las especificaciones.

## Corrección
- El AJAX de especificaciones ahora envía `articulo_id`.
- El backend resuelve `ArticuloMicrosip -> clave` y busca la especificación por la clave real.
- Se conserva compatibilidad con el parámetro anterior `clave_pt`.
- La normalización de nombres de máquina permite coincidencias como `Leshan 02` vs `LESHAN 02`.
- Se agregó una migración idempotente `0004_reparar_cargar_especificaciones.py` para completar especificaciones si la base anterior tenía la migración 0003 aplicada pero los datos no cargados.
- La base incluida ya contiene las especificaciones cargadas y las migraciones 0003/0004 registradas.

## Flujo esperado
1. Seleccionar Clave PT.
2. Seleccionar Máquina.
3. El sistema consulta la especificación para esa combinación.
4. Se rellenan automáticamente Ciclo, Cavidad y Peso.
5. Al guardar, el formulario vuelve a resolver esos valores en servidor para evitar inconsistencias.
