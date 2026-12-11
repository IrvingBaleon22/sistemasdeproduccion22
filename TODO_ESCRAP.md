# TODO: Implementar Módulo Escrap - Gestión Scrap/Desperdicios

Estado: En progreso (BLACKBOXAI)

## Pasos del Plan (marcar al completar):

### 1. Crear estructura app escrap/ ✅
- [x] apps.py
- [x] models.py (Scrap: codigo, categoria, cantidad_scrap, maquina=FK)
- [x] admin.py
- [x] views.py (index CRUD)
- [x] urls.py

### 2. Editar configs
- [ ] settings.py (INSTALLED_APPS)
- [ ] sistema_almacen/urls.py (include)

### 3. UI
- [ ] templates/escrap/index.html
- [ ] static/escrap/escrap.js

### 4. Follow-up
- [ ] makemigrations escrap
- [ ] migrate
- [ ] runserver + test /escrap/
- [ ] Opcional: add_escrap.py

## Modelo Propuesto:
Scrap:
- codigo: CharField
- categoria: CharField
- cantidad_scrap: DecimalField
- maquina: FK(Maquina)
- fecha: DateField auto_now

**Progreso: 5/12 pasos**
