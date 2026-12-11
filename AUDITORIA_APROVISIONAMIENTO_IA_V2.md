# AUDITORÍA Y MEJORA — SISTEMA DE ALMACÉN / APROVISIONAMIENTO IA v2

## 1. Arquitectura encontrada

Proyecto Django modular con:
- `pedidos_produccion`: demanda, ODF/LOTE, cliente, PT, cantidad, ciclo, cavidades y máquina.
- `programa_produccion`: programación, turnos, producción real y avance.
- `aprovisionamiento_materiales`: encabezado del aprovisionamiento, materiales, lotes, estados y bitácora.
- `articulos_microsip`: catálogo, existencia, grupo, unidad y prioridad.
- `alta_productos_especificaciones`: ficha técnica del PT (peso, ciclo, cavidades, pigmento, MP, molde, línea, etc.).
- `paros_maquinaria`, `escrap`, `actividades_fuera_maquina`, `operadores`, `maquinas`, `clientes`.
- `asistente_ia`: asistente local integrado al sistema.

Se revisaron 436 entradas del ZIP; 151 archivos Python fueron validados sintácticamente.

## 2. Problema principal detectado

El asistente anterior era útil como consulta general, pero trataba `material`, `resina` y `stock` como búsquedas simples. No tenía una capa de decisión específica para aprovisionamiento de transformación de plásticos.

Además, el sistema tenía los datos necesarios para una primera versión de MRP operativo, pero estaban separados entre Pedido, Especificación PT, Artículo Microsip y Material Aprovisionado.

## 3. Mejora implementada

Se agregó `asistente_ia/experto_aprovisionamiento.py`.

El nuevo experto:
1. Relaciona Pedido → PT → Especificación → Aprovisionamiento → Materiales → Stock.
2. Calcula kg teóricos:
   `cantidad de piezas × peso de pieza (g) / 1000`.
3. Compara kg teóricos contra kg registrados.
4. Compara requerido, surtido y existencia.
5. Identifica materiales SIN STOCK, INSUFICIENTES y PENDIENTES DE SURTIR.
6. Verifica que los porcentajes de formulación sumen 100%.
7. Evalúa calidad de datos del aprovisionamiento.
8. Detecta pedidos vencidos.
9. Reporta riesgo: CRÍTICO / ALTO / MEDIO / CONTROLADO.
10. Genera acciones recomendadas.
11. Mantiene trazabilidad por lote.
12. Expone un endpoint JSON para integrar dashboards u otras pantallas.

## 4. Nuevas consultas del asistente

Ejemplos:
- `Analiza el aprovisionamiento de BB00001`
- `¿Qué materiales están en riesgo?`
- `¿Cuántos kilos necesito?`
- `¿Qué materiales faltan?`
- `Dame el semáforo de materiales`
- `Analiza el aprovisionamiento 12`

El código BB##### se reconoce como pedido/folio del sistema actual.

## 5. UI integrada

En `aprovisionamiento_materiales/index.html` se agregó:
- Botón **Analizar con IA experta**.
- Modal de análisis.
- Semáforo de riesgo.
- Calidad de datos.
- Kg teóricos vs kg registrados.
- Tabla de requerido / surtido / stock / estado.
- Hallazgos y acciones recomendadas.

## 6. API nueva

`GET /asistente/analisis-aprovisionamiento/<id>/`

Entrega información estructurada para futuras pantallas, Power BI o una capa LLM.

## 7. Criterio industrial utilizado

La IA NO inventa:
- puntos de reorden,
- stock de seguridad,
- lead time,
- merma objetivo,
- consumo estándar no registrado.

Cuando falta un parámetro, lo marca como dato faltante.

Esto es intencional: en aprovisionamiento de moldes/plásticos es preferible una alerta auditable a una recomendación numérica inventada.

## 8. Próxima evolución recomendada

Para convertirlo en un MRP de materiales más completo, el siguiente paso es agregar al catálogo:
- stock mínimo,
- stock de seguridad,
- stock máximo,
- lead time de proveedor,
- proveedor preferente,
- lote mínimo de compra,
- múltiplo de compra,
- costo estándar,
- merma objetivo,
- material alterno autorizado.

Después se puede calcular:
`Necesidad neta = Demanda + Seguridad - Stock disponible - Stock reservado`

y generar una propuesta de compra/traslado.

## 9. Observaciones de seguridad encontradas

La auditoría detectó `DEBUG=True`, una `SECRET_KEY` escrita directamente en settings y varios `csrf_exempt`. No fueron alterados en esta versión porque cambiar seguridad/infraestructura sin validar el entorno de despliegue puede romper la instalación existente.

Antes de producción se recomienda:
- SECRET_KEY por variable de entorno,
- DEBUG=False,
- ALLOWED_HOSTS restringidos,
- CSRF correcto en todos los POST,
- permisos por rol,
- auditoría de cambios de stock,
- transacciones para movimientos de inventario.

## 10. Validación

- Sintaxis Python: OK en 151 archivos.
- No se pudo ejecutar `manage.py check` en este entorno porque Django no está instalado en el runtime de análisis.
- No se agregaron migraciones de base de datos en esta v2; la mejora se implementó sobre los modelos existentes para minimizar riesgo de incompatibilidad.

## Ajuste V2.1 — Alta de Productos PT y Especificaciones

Se modificó el módulo `alta_productos_especificaciones` para que **ArticuloMicrosip sea el catálogo maestro**.

- Los productos PT visibles se obtienen de `articulos_microsip.ArticuloMicrosip`.
- La clave, descripción y unidad de medida se heredan automáticamente.
- El módulo ya no permite altas, edición ni eliminación manual de productos PT.
- Cada artículo existente puede recibir una o varias especificaciones técnicas.
- Al guardar/editar una especificación se vuelve a sincronizar la identidad del PT con Microsip.
- Se mantienen las relaciones existentes con Aprovisionamiento, Pedidos y Asistente IA mediante `ProductoPT`/`EspecificacionPT`.
- La base incluida contiene 24 artículos Microsip; al abrir el módulo se generan/sincronizan automáticamente sus registros técnicos PT sin duplicar artículos.


## Correccion V2.5 - Error tabla RegistroProduccion

Se corrigio el error `no such table: programa_produccion_registroproduccion`. La version incluye la migracion `0004_registroproduccion.py`, la tabla correspondiente en la base SQLite distribuida y scripts `reparar_produccion.bat` e `iniciar_sistema.bat`. El registro de produccion queda separado por fecha + turno y permite crear/editar/eliminar registros.
