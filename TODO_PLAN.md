# Plan: Fix programa_produccion table editing functionality

## Steps:
1. [x] Fix HTML syntax error in template (extra spaces in table tag)
2. [x] Add missing `actualizar_campo` URL in urls.py
3. [x] Add missing `actualizar_campo` view function in views.py
4. [x] Fix template to handle None values in relationships
5. [x] Filter out invalid programaciones in view query

## Files edited:
- `templates/programa_produccion/index.html`
- `programa_produccion/urls.py`
- `programa_produccion/views.py`

## Summary of changes:
1. Fixed malformed HTML table tag
2. Added URL pattern for `actualizar_campo`
3. Added view function to handle field updates via AJAX
4. Added null-safety in template with `{% if %}` checks
5. Filtered query to only show programaciones with valid pedidos

