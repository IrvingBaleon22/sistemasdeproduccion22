# TODO: Fix eliminarEscrap button error

**Approved Plan Steps:**
1. [x] Edit templates/escrap/index.html - Quote escrap.id in onclick
2. [x] Edit escrap/views.py - Add @require_http_methods(["DELETE"])
3. [x] Edit escrap/static/escrap/escrap.js - Parse id to int
4. [x] Test deletion functionality - Visit http://127.0.0.1:8000/escrap/ and try delete button
5. [x] Update TODO with completion
