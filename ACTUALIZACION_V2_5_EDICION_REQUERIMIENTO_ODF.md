# V2.5 – Edición del requerimiento de materiales ODF

## Cambios
- Se agrega la acción **Editar datos ODF** en el formato imprimible.
- Se pueden modificar los datos del encabezado: lote, fechas, preparado, color, tiempos, gramos por kilo, peso, departamento de inspección, piezas por bolsa, máquina, soplo, ciclo, molde, accesorios, ODP, fechas solicitada/requerida, cantidad, total, descripción, línea, ODF, clave, tolerancia, piezas por hora y datos del cliente.
- Los datos editados se guardan por aprovisionamiento en `datos_odf` y no alteran el catálogo global de Especificaciones PT ni otros pedidos.
- Se registra una entrada en la bitácora al guardar.
- Se aceptan cantidades con coma o punto: `1,827` / `1.827` se interpretan como `1827`; `1,827.50` / `1.827,50` como `1827.50`. Los campos de piezas/cantidad son enteros; tiempos, pesos y gramos admiten decimales.

## Instalación
1. Haz una copia de seguridad de la carpeta y de la base de datos actual.
2. Extrae el ZIP sobre una carpeta nueva (no encima de la instalación activa).
3. Activa el entorno virtual y ejecuta:
   `python manage.py migrate`
4. Inicia Django normalmente.

La migración `0010_datos_odf_editables` agrega una columna JSONField; no elimina ni reinicializa usuarios, pedidos, lotes ni movimientos.

## Permisos
La edición queda limitada al creador de la ODF y al administrador, además del permiso de escritura del módulo.
