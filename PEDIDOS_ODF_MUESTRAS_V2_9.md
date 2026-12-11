# V2.9 — Pedidos de Producción: ODF y Muestras

## Funcionalidad
El módulo **Pedidos de Producción** ahora permite elegir el tipo de documento:

- **ODF**
- **Muestras**

El campo es obligatorio al crear un registro.

## Folios automáticos
- ODF: conserva la nomenclatura histórica `BB#####`.
- Muestras: utiliza `M#####`.
- El número se genera en servidor; el usuario no lo captura.
- El campo visible se presenta como **Folio**.
- Los registros históricos se conservan como ODF para mantener compatibilidad.

## Compatibilidad
El campo existente `odf` **no se reutiliza** para el nuevo tipo. Continúa representando el molde/herramienta asociado a la especificación PT cuando corresponde. Esto evita romper la trazabilidad de Paros, Scrap, Programa de Producción y Aprovisionamiento.

## Edición
El tipo queda bloqueado después de crear el registro para evitar cambiar el significado de un folio ya utilizado por otros módulos.

## Migración
Ejecutar en el proyecto:

```bat
python manage.py migrate
```

También se incluye `actualizar_base_datos.bat`.
