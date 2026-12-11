from decimal import Decimal, InvalidOperation
from django.db import migrations


DECIMAL_FIELDS = [
    'peso_tolerancia',
    'ciclo',
    'pigmento_gr_x_kilo',
    'peso',
    'tiempo_mezclado',
    'tiempo_soplado',
    'peso_pieza',
]
INTEGER_FIELDS = ['piezas_empaque', 'cavidades']


def normalize_numeric_columns(apps, schema_editor):
    """Repair legacy SQLite rows that contain non-numeric text in numeric fields.

    SQLite is permissive and can persist text such as ``0.5O`` in a
    DecimalField. Django's DecimalField converter then raises InvalidOperation
    when the page is read. This migration works with raw SQL so it can repair
    the rows before Django attempts to deserialize them through the model.
    """
    if schema_editor.connection.vendor != 'sqlite':
        return

    table = 'alta_productos_especificaciones_especificacionpt'
    quote = schema_editor.quote_name
    cursor = schema_editor.connection.cursor()

    for field in DECIMAL_FIELDS:
        cursor.execute(
            f'SELECT id, {quote(field)} FROM {quote(table)} '
            f'WHERE typeof({quote(field)}) = \'text\''
        )
        for row_id, raw in cursor.fetchall():
            text = '' if raw is None else str(raw).strip().replace(',', '')
            try:
                value = Decimal(text)
                # Store as a SQLite numeric value, not text.
                normalized = float(value)
            except (InvalidOperation, ValueError, TypeError):
                normalized = 0.0
            cursor.execute(
                f'UPDATE {quote(table)} SET {quote(field)} = %s WHERE id = %s',
                [normalized, row_id],
            )

    for field in INTEGER_FIELDS:
        cursor.execute(
            f'SELECT id, {quote(field)} FROM {quote(table)} '
            f'WHERE typeof({quote(field)}) = \'text\''
        )
        for row_id, raw in cursor.fetchall():
            text = '' if raw is None else str(raw).strip().replace(',', '')
            try:
                value = int(float(text))
            except (ValueError, TypeError):
                value = 0
            cursor.execute(
                f'UPDATE {quote(table)} SET {quote(field)} = %s WHERE id = %s',
                [value, row_id],
            )


def reverse_noop(apps, schema_editor):
    # The repair is intentionally not reversed; restoring invalid SQLite data
    # would make the application unreadable again.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ('alta_productos_especificaciones', '0004_reparar_cargar_especificaciones'),
    ]

    operations = [
        migrations.RunPython(normalize_numeric_columns, reverse_noop),
    ]
