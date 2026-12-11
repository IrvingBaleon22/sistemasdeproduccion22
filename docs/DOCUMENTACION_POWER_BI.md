# Conexión Power BI — Everest

## Endpoint

`GET /api/powerbi/data/?token=TU_TOKEN`

## Configuración del servidor

Windows PowerShell:

```powershell
$env:POWERBI_API_TOKEN="REEMPLAZAR_POR_UN_TOKEN_LARGO"
python manage.py runserver 0.0.0.0:4000
```

Producción: configurar la variable como secreto del servicio, no en el repositorio.

## Power BI Desktop

1. Obtener una URL HTTPS accesible.
2. Abrir **Obtener datos → Web**.
3. Introducir la URL del endpoint con el token.
4. Seleccionar las tablas JSON `pedidos`, `aprovisionamientos`, `programa`, `produccion_turnos`, `paros`, `escrap` y `existencias`.
5. Modelar relaciones por ODF/Pedido/Clave PT según el reporte.

## Power BI Service

Si Django está en una PC/servidor de red privada, Power BI Service no puede alcanzar directamente `localhost` o `192.168.x.x`. Para actualización programada usar una publicación HTTPS accesible o un On-premises data gateway según la arquitectura de infraestructura.

## Seguridad

Nunca publicar el endpoint sin token en Internet. Usar HTTPS, rotación de tokens y control de firewall.
