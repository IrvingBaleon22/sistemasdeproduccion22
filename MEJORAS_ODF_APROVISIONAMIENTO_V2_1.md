# Mejoras ODF y cantidades – V2.1

## Cambios incluidos

- Edición de ODF existente por su creador o por superusuario, respetando el bloqueo de órdenes con materiales liberados.
- El administrador puede corregir también los identificadores ODF y Lote; los perfiles no administradores conservan esos campos protegidos.
- Historial auditable `ODFHistorialCambio`: usuario, fecha y valores anterior/nuevo. Se consulta desde el Django Admin, sección **Cambios de ODF**.
- Conversión numérica robusta en servidor y navegador para cantidades de producción, materiales y asignaciones por lote.
- Unidades de piezas (Pza/Pzas/Pieza/Unidad): un separador único se interpreta como miles. Ej.: `1.827` o `1,827` = 1827.
- Unidades fraccionables (Kgs/Lts, etc.): un separador único con hasta tres cifras decimales se interpreta como decimal. Ej.: `3.750` = 3.750; `125,500` = 125.500.
- Cuando aparecen punto y coma, el último separador se toma como decimal: `1,827.50` y `1.827,50` = 1827.50.
- El backend guarda cantidades como valores numéricos Decimal y valida valores inválidos.
- Se conserva el flujo transaccional de restitución/consumo y PEPS existente.

## Aplicación

1. Respaldar la base de datos y la carpeta del proyecto.
2. Activar el entorno virtual.
3. Ejecutar `python manage.py migrate`.
4. Reiniciar el servidor Django.
5. Verificar una ODF de prueba y revisar **Cambios de ODF** en `/admin/`.

## Precaución de interpretación

En unidades fraccionables, `1,827` se interpreta como 1.827, mientras que en piezas se interpreta como 1827. Para evitar ambigüedad, capturar las cantidades conforme a la unidad mostrada en la pantalla.
