# v3.35 — Escrap: catálogo de códigos de scrap y categoría Envase / Tapa / Otro

Incluye lo de v3.34 (seleccionar y modificar especificaciones).

- Nuevo catálogo **Códigos de scrap** (módulo Escrap): selector "Categoría : Envase / Tapa / Otro" y lista Código · Descripción · Categoría con icono de bote de basura para eliminar. Se pueden agregar códigos nuevos debajo de la lista.
- Se cargan los 22 códigos de la lista original (A … JL) en la categoría Envase.
- "Nuevo registro" ahora pide Categoría y luego el Código de scrap del catálogo (ya no se teclea). El código y la categoría se guardan en el registro.
- El código ya no es único por registro: se puede capturar el mismo código (por ejemplo A) en varios registros.
- Al eliminar un código del catálogo, los registros ya capturados conservan su código y categoría.
- Corrección: el botón de eliminar un registro de escrap mostraba "Error al eliminar" aunque sí lo eliminaba.

Migraciones nuevas: escrap 0003 y 0004 (se aplican solas con iniciar_sistema.bat o `python manage.py migrate`).
