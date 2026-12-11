# v3.17 - Reparación de especificaciones numéricas

Se corrigió un problema de SQLite que permitía almacenar texto no numérico en campos DecimalField.

Ejemplo detectado: `peso_pieza = 0.5O`. Django fallaba al abrir `Alta de Productos PT y Especificaciones` con `decimal.InvalidOperation`.

## Qué hace esta versión
- Incluye migración `0005_normalizar_valores_numericos.py`.
- Repara automáticamente valores no numéricos en campos DecimalField e IntegerField.
- La base incluida ya fue saneada.
- Conserva la carga de especificaciones y el AJAX PT + máquina para Ciclo/Cavidad/Peso.

## Instalación
En una base existente:

```bat
python manage.py migrate
python manage.py runserver
```

No ejecutar `makemigrations` por este cambio: la migración ya está incluida.
