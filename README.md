# Sistema de Producción Everest

**© 2026 Sistema de Producción Everest desarrollado por IBN SOLUTIONS SOFTWARE**

Sistema Django para pedidos, ODF, aprovisionamiento, PEPS, programación de producción, turnos, paros, scrap, catálogos, reportes y análisis.

## Documentación

- `DOCUMENTACION_SISTEMA_EVEREST.md` — manual técnico y operativo.
- `DOCUMENTACION_POWER_BI.md` — conexión con Power BI.
- `CHANGELOG.md` — historial de cambios.
- `AUDITORIA_PROYECTO_V3_25.md` — auditoría de la versión anterior.

## Instalación

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py runserver
```

## Flujo crítico

`Clave PT → Pedido/ODF → Aprovisionamiento → Liberación → Programa de Producción → Producción por turno → Reportes/IA/Power BI`
