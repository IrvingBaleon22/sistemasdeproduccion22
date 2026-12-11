# Auditoría del proyecto - v3.25

## Alcance
Revisión estática de la versión v3.24 entregada por el usuario y aplicación de la mejora solicitada en `Pedidos de Producción`.

- 236 archivos Python/HTML/Markdown inspeccionables en el paquete.
- 50 archivos de migración Django.
- 79 rutas `path()` detectadas en los `urls.py`.
- Base SQLite incluida: 566 artículos Microsip, sin pedidos/aprovisionamientos/programaciones operativas en la copia de prueba incluida.

No se levantó Django en este entorno porque el paquete Django no está instalado aquí; por ello esta auditoría no sustituye una prueba funcional en el servidor Windows del usuario.

## Cambio solicitado implementado

### Pedidos de Producción -> Clave PT

Antes:
- `Clave PT` era un `ModelChoiceField` que mostraba un selector basado en el ID del artículo.

Ahora:
- `Clave PT` es un campo de texto.
- El usuario puede escribir directamente la clave, por ejemplo `AL060241020`.
- Se ofrece `datalist` con las claves PT del catálogo para ayudar a capturar.
- La búsqueda es exacta e insensible a mayúsculas/minúsculas.
- Al encontrar la clave se carga automáticamente:
  - descripción del artículo;
  - cliente asociado;
  - datos técnicos de máquina cuando existe la especificación correspondiente.
- El servidor valida nuevamente la clave contra `ArticuloMicrosip`, por lo que no se puede guardar una clave inexistente.
- La edición de pedidos usa el mismo comportamiento.
- Se agregó compatibilidad para conservar el tipo de documento durante la edición mediante un campo oculto, porque un `<select disabled>` no se envía en un POST HTML.

## Integración revisada

`PedidoProduccion.clave_pt` continúa siendo una FK hacia `ArticuloMicrosip`. La interfaz cambia a captura por clave, pero el formulario convierte la clave escrita al objeto real antes de guardar. Esto evita romper relaciones con Aprovisionamiento, Especificaciones, Escrap y Programa de Producción.

El flujo principal queda:

`Clave PT escrita -> ArticuloMicrosip -> Pedido/ODF -> Aprovisionamiento -> Liberación -> Programa de Producción -> Producción por turno`

## Hallazgos para seguimiento

1. Hay varios endpoints POST marcados con `@csrf_exempt`, principalmente en Programa de Producción, Aprovisionamiento, Escrap y Clientes. Es recomendable retirar `csrf_exempt` y enviar el token CSRF desde JavaScript.
2. Los módulos `actividades_fuera_maquina` y `operadores` siguen en `INSTALLED_APPS` aunque están ocultos de la navegación. Si se desea eliminarlos completamente, deben retirarse también de configuración y migraciones solo después de verificar dependencias.
3. El repositorio conserva varios archivos `TODO_*`; algunos describen trabajos ya realizados parcialmente. Conviene consolidarlos para que no se confunda documentación histórica con pendientes reales.
4. La regla de una programación por ODF se protege actualmente en la vista mediante una consulta. Como refuerzo de integridad sería conveniente una restricción única sobre `ProgramacionProduccion.aprovisionamiento` cuando no sea nulo, después de revisar datos existentes.
5. La copia SQLite incluida no contiene registros operativos de prueba; las pruebas funcionales de la cadena Aprovisionamiento -> Programa deben ejecutarse en la base real o con datos de prueba.
6. El guardado de un aprovisionamiento marcado como completo ya aplica PEPS y deja la ODF en estado completo; la acción explícita de liberar existe como protección para aprovisionamientos capturados como pendientes. Debe mantenerse clara esta diferencia en la interfaz para evitar doble interpretación del flujo.

## Validaciones realizadas en esta entrega

- `pedidos_produccion/forms.py` compila con `py_compile`.
- `pedidos_produccion/views.py` compila con `py_compile`.
- `pedidos_produccion/urls.py` compila con `py_compile`.
- La plantilla HTML fue parseada y no presenta IDs HTML duplicados.
- Se verificó que la referencia antigua a `articuloId` ya no existe en la función de carga de especificación.
