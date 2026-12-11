# Integración transversal y analítica — Everest

## Flujo de información

**Pedido/ODF → PT/Cliente → Aprovisionamiento → Existencias/PEPS → Programa de Producción → Producción por turno → Máquina → Paros / Scrap → Indicadores → Dashboard / Centro de Reportes / Asistente IA**

La capa `sistema_almacen/operacion.py` centraliza los indicadores para evitar que cada pantalla calcule el estado operativo de forma diferente.

## Dashboard

Incluye:
- Pedidos y ODF/Muestras.
- Producción del mes y cumplimiento.
- Máquinas activas e inactivas.
- Paros abiertos y horas de paro.
- Scrap del mes.
- Aprovisionamientos pendientes.
- Stock crítico.
- Trazabilidad de ODF entre aprovisionamiento, programación, producción y scrap.

## Centro de Reportes

Se mantiene la exportación a Excel de los módulos existentes y se agregan KPIs integrados para Dirección General. Power BI deja de mostrarse en la navegación y en la interfaz.

## Asistente IA

Además de las consultas existentes, puede utilizar funciones de solo lectura para:
- Indicadores operativos.
- Estado integrado de máquinas.
- Eficiencia de una ODF.
- Trazabilidad de una ODF.
- Detección de riesgos operativos.
- Resumen ejecutivo para Dirección General.

Las funciones respetan los permisos del usuario y no ejecutan acciones de escritura.
