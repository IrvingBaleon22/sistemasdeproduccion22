# v3.21 - ODF aprovisionada seleccionable y resolución automática

Se corrige el flujo Programa de Producción -> ODF:

- Al seleccionar una ODF/pedido, el frontend sincroniza automáticamente el aprovisionamiento completo correspondiente.
- Si el navegador no envía `aprovisionamiento_id`, el backend busca automáticamente el último aprovisionamiento completo de esa ODF.
- Se mantiene la regla: una ODF solo puede programarse cuando su aprovisionamiento está completo.
- Se mantiene la trazabilidad Aprovisionamiento -> ODF -> Programación.
- La prioridad continúa recalculándose por fecha requerida, inicio, término e ID.

Instalación:

    python manage.py migrate
    python manage.py runserver

Si una ODF no aparece en el selector, revisar en Aprovisionamiento de Materiales que esté guardada con estado `Completo` y `completo=True` y vinculada a un Pedido de Producción.
