# EEP Sistema Completo V2.3 — Corrección de edición ODF

Este paquete contiene el proyecto Django completo (aplicaciones, plantillas,
archivos estáticos, migraciones, scripts y documentación) basado en la entrega
V2.2 recibida.

## Corrección principal
- Los usuarios `is_staff`, superusuarios y usuarios con permiso
  `pedidos_produccion.change_pedidoproduccion` se consideran administradores
  de ODF dentro de la aplicación.
- Para esos perfiles se habilita la edición de los campos ODF y Lote en el
  modal de edición, además de conservar la validación de permisos en servidor.
- Se mantiene el historial de cambios y la protección de movimientos PEPS:
  cambiar datos de una ODF no reescribe consumos históricos.

## Instalación
1. Respaldar la base de datos y el archivo `.env`.
2. Descomprimir el ZIP completo.
3. Configurar el entorno virtual e instalar `requirements.txt`.
4. Restaurar/usar la base de datos correspondiente.
5. Ejecutar `python manage.py migrate`, `python manage.py check` y
   `python manage.py runserver`.

No sustituir una base de datos productiva por `db_limpia_v3_12.sqlite3`.
