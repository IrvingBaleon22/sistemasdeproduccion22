# EEP v3.12 - Instalación corregida

## Qué se corrigió

- Se eliminó el problema de migración de `aprovisionamiento_materiales.0003_requerimientos_eep`.
- La migración 0003 incluye una reparación preventiva de ForeignKeys huérfanas existentes.
- La base `db.sqlite3` incluida ya tiene aplicadas todas las migraciones del proyecto.
- La integración de `Integración EEP.xlsx / BD_Plantilla` está cargada.
- Se incluyen 4,169 relaciones PT -> Cliente -> Material.
- Se incluye el catálogo de moldes y la relación de moldes con especificaciones.
- Se mantienen PEPS, ODF/Muestras, pedidos, producción, paros, scrap y demás módulos de la versión anterior.

## Instalación recomendada

1. Descomprime este ZIP en una carpeta nueva.
2. Activa tu entorno virtual.
3. Ejecuta:

```bat
python manage.py migrate
```

Debe indicar que no hay migraciones pendientes o, si tu versión de Django detecta alguna diferencia local, aplicarlas sin errores.

4. Ejecuta:

```bat
python manage.py runserver
```

## Si vienes de una instalación que ya fallaba

No mezcles las migraciones nuevas con archivos antiguos. Sustituye el proyecto completo por esta versión.

La base incluida es una base limpia de operación, conservando los catálogos y configuraciones de la versión del proyecto y cargando EEP.

Si necesitas conservar datos operativos de una base anterior, haz primero una copia de `db.sqlite3`. No la sustituyas sin respaldo.
