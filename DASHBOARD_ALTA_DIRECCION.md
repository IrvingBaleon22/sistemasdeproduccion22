# Dashboard Alta Dirección

Ubicación: pestaña **Dashboard Alta Dirección** (la principal) dentro del *Centro de Reportes* (`/reportes/`). La pestaña **Reportes operativos** conserva las exportaciones a Excel. También abre solo en `/reportes/dashboard/` (pantalla completa / TV).
Acceso: mismo permiso que Reportes (`informes_powerbi.view_informes`). Es de solo consulta.

## Qué combina
Pedidos/ODF → Aprovisionamiento → Programa → Producción → Paros → Scrap → Inventario.

- Lectura ejecutiva y alertas automáticas (ODF vencidas, calidad, disponibilidad, stock crítico, lotes caducados/por caducar, datos incompletos).
- KPIs: piezas, cumplimiento del programa, OEE estimado, horas de paro, scrap, ODF vencidas, aprovisionamientos pendientes, inventario en Kgs.
- Gráficas: tendencia producción/paros/scrap, comparativo por máquina, Pareto de paros, embudo de ODF, paros por categoría, scrap por categoría, producción por turno.
- Scorecard por máquina y trazabilidad por ODF con semáforo.
- Filtros: mes actual, mes anterior, 30/90 días, año, todo, o rango personalizado. Auto-actualización cada 5 min (modo pantalla).
- Salidas: **Excel consolidado** (7 hojas) e **Imprimir / PDF**.

## Definiciones
- Disponibilidad = hrs trabajadas / (hrs trabajadas + hrs de paro)
- Rendimiento = piezas reales / piezas teóricas (3600 / ciclo × cavidades × hrs), tope 100 %
- Calidad = kg buenos / (kg buenos + kg scrap)
- OEE estimado = Disponibilidad × Rendimiento × Calidad
- Semáforo ODF: rojo vencida · amarillo ≤ 3 días · verde en tiempo · azul completada

El Rendimiento usa el ciclo y cavidades de la programación (los que ahora se editan en Captura Producción).

## Archivos
- `sistema_almacen/dashboard_direccion.py` (cálculo, vistas, Excel)
- `templates/informes_powerbi/_dashboard_body.html` (contenido compartido) · `dashboard_direccion.html` (página independiente)
- `sistema_almacen/urls.py` (3 rutas) · `templates/informes_powerbi/index.html` (pestañas) · `sistema_almacen/reportes.py` (contexto)
