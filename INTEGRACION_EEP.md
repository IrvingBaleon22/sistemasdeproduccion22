# Integración de materiales por PT y Pedido

Se integró `Integración EEP.xlsx`, hoja `BD_Plantilla`, al módulo **Aprovisionamiento de Materiales**.

## Funcionamiento

1. Se selecciona un **Pedido de Producción**.
2. El pedido aporta automáticamente su **Clave PT** y **Cliente**.
3. Aprovisionamiento consulta la tabla `RequerimientoMaterialPT` usando **PT + Cliente**.
4. Se muestran los artículos de la lista EEP, incluyendo:
   - Clave del artículo
   - Descripción
   - Tipo de material (`Clave Resina`, `Bolsa`, `Corrugado`, `Master/Pigmento`, `Tarima`, etc.)
   - Opción
   - Datos de peso/resina/bolsa cuando existen en el Excel
   - Accesorios
   - Existencia actual
5. Los artículos quedan relacionados con `ArticulosMicrosip`, por lo que pueden utilizarse en el aprovisionamiento y en PEPS.

## Fuente y alcance

La integración carga 4,169 relaciones de material provenientes de la hoja `BD_Plantilla`, 51 nombres de cliente y 168 claves únicas de material.

La hoja fuente define **qué artículos corresponden a cada PT/cliente**, pero no contiene una fórmula única de cantidad requerida para todos los tipos de material. Por eso la integración no inventa cantidades: la cantidad de aprovisionamiento queda en 0 hasta que el usuario la capture o se defina posteriormente una fórmula específica por tipo.

## Migración

Después de instalar esta versión ejecutar:

```text
python manage.py migrate
```

La migración `aprovisionamiento_materiales.0003_requerimientos_eep` crea la estructura y carga el catálogo.
