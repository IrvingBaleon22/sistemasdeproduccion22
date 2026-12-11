// escrap.js - Gestión AJAX
function csrfToken() {
    const el = document.querySelector('[name=csrfmiddlewaretoken]');
    return el ? el.value : '';
}

function mostrarFormNuevo() {
    document.getElementById('formNuevo').style.display = 'block';
}

// ---------- Catálogo de códigos de scrap ----------
const CODIGOS = JSON.parse(document.getElementById('codigosScrapData').textContent || '[]');

function filtrarCatalogo() {
    const cat = document.getElementById('csCategoria').value;
    let visibles = 0;
    document.querySelectorAll('#csLista tr').forEach(tr => {
        const ok = tr.dataset.cat === cat;
        tr.style.display = ok ? '' : 'none';
        if (ok) visibles++;
    });
    document.getElementById('csLista').style.display = visibles ? '' : 'none';
    document.getElementById('csVacio').style.display = visibles ? 'none' : 'block';
    document.getElementById('csAgregarCat').textContent = cat;
}

function eliminarCodigoScrap(id, btn) {
    const fila = btn.closest('tr');
    const cod = fila.children[0].textContent.trim();
    if (!confirm('¿Eliminar el código ' + cod + ' del catálogo?\nLos registros de escrap ya capturados no se modifican.')) return;
    fetch('/escrap/codigos/eliminar/' + id + '/', {
        method: 'POST',
        headers: { 'X-CSRFToken': csrfToken() },
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) { location.reload(); }
        else { alert(data.error || 'No fue posible eliminar el código'); }
    })
    .catch(() => alert('Error al eliminar el código'));
}

function agregarCodigoScrap() {
    const fd = new FormData();
    fd.append('categoria', document.getElementById('csCategoria').value);
    fd.append('codigo', document.getElementById('csNuevoCodigo').value);
    fd.append('descripcion', document.getElementById('csNuevaDescripcion').value);
    fetch('/escrap/codigos/crear/', {
        method: 'POST',
        body: fd,
        headers: { 'X-CSRFToken': csrfToken() },
    })
    .then(r => r.json().then(data => ({ ok: r.ok, data })))
    .then(({ ok, data }) => {
        if (ok && data.success) {
            // Se conserva la categoría que el usuario estaba viendo.
            try { sessionStorage.setItem('csCategoria', document.getElementById('csCategoria').value); } catch (e) {}
            location.reload();
        } else {
            alert(data.error || 'No fue posible agregar el código');
        }
    })
    .catch(() => alert('Error al agregar el código'));
}

// ---------- Formulario de registro: categoría -> código ----------
function llenarCodigosForm() {
    const cat = document.getElementById('formCategoria').value;
    const sel = document.getElementById('formCodigo');
    sel.innerHTML = '';
    const ph = document.createElement('option');
    ph.value = '';
    ph.textContent = 'Selecciona el código';
    sel.appendChild(ph);
    CODIGOS.filter(c => c.categoria === cat).forEach(c => {
        const o = document.createElement('option');
        o.value = c.id;
        o.textContent = c.codigo + ' – ' + c.descripcion;
        sel.appendChild(o);
    });
}

document.addEventListener('DOMContentLoaded', function () {
    const selCat = document.getElementById('csCategoria');
    try {
        const g = sessionStorage.getItem('csCategoria');
        if (g && Array.from(selCat.options).some(o => o.value === g)) selCat.value = g;
    } catch (e) {}
    selCat.addEventListener('change', filtrarCatalogo);
    filtrarCatalogo();
    document.getElementById('csAgregar').addEventListener('click', agregarCodigoScrap);
    document.getElementById('csNuevaDescripcion').addEventListener('keydown', e => {
        if (e.key === 'Enter') { e.preventDefault(); agregarCodigoScrap(); }
    });

    document.getElementById('formCategoria').addEventListener('change', llenarCodigosForm);
    llenarCodigosForm();
});

document.getElementById('formEscrap').addEventListener('submit', function (e) {
    e.preventDefault();
    const formData = new FormData(this);

    fetch('/escrap/crear/', {
        method: 'POST',
        body: formData,
        headers: { 'X-CSRFToken': csrfToken() },
    })
    .then(r => r.json().then(data => ({ ok: r.ok, data })))
    .then(({ ok, data }) => {
        if (ok && data.success) {
            location.reload();
        } else {
            alert(data.error || 'No fue posible guardar el registro');
        }
    })
    .catch(() => alert('Error al guardar'));
});

function eliminarEscrap(id) {
    if (confirm('¿Eliminar este registro?')) {
        fetch('/escrap/eliminar/' + id + '/', {
            method: 'DELETE',
            headers: { 'X-CSRFToken': csrfToken() },
        })
        .then(r => r.json().then(data => ({ ok: r.ok, data })))
        .then(({ ok, data }) => {
            if (ok && data.success) {
                location.reload();
            } else {
                alert(data.error || 'No fue posible eliminar el registro');
            }
        })
        .catch(() => alert('Error al eliminar'));
    }
}
