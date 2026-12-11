# TODO: Project-wide Audit & Fixes
## Plan Steps:
- [x] 1. Security: Update settings_fixed.py (DEBUG=False prod, ALLOWED_HOSTS, remove duplicates)
- [ ] 2. Clean JS DEBUG: Remove console.log in index.html, add updateTurnoInline()
- [ ] 3. CORS: Implement TODO_CORS_FIX.md
- [ ] 4. Read/implement TODO_EDITAR_PROGRAMACIONES.md, TODO_IMPLEMENTAR_PROGRAMA_PRODUCCION.md
- [x] 5. python manage.py check --deploy ✅ 6 warnings (security - prod settings)
- [ ] 6. Fix custom template filters if broken (|split, |dictsort, |get_item)
- [ ] 7. Test all apps (maquinas, pedidos_produccion, etc.)
- [ ] 8. Mark complete & cleanup TODOs

