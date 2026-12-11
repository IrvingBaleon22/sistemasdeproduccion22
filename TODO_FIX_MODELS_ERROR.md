# TODO: Fix ProgramacionProduccion models error
## Plan Steps:
- [x] 1. Delete duplicate outdated file: sistema_almacen/programa_produccion/models.py
- [x] 2. Run python manage.py makemigrations programa_produccion
- [x] 3. Run python manage.py migrate
- [x] 4. Test: python manage.py runserver (confirm no model error)
- [x] 5. Check views.py imports (OK: from .models)
- [x] 6. Cleanup empty sistema_almacen/programa_produccion/ dir if exists
- [x] 7. Mark complete

