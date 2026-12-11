function updateTurnoInline(input) {
    const programacionId = input.dataset.programacion;
    const turno = input.dataset.turno;
    const cantidad = input.value;
    
    fetch('/programa_produccion/actualizar_turno/', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCookie('csrftoken')
        },
        body: JSON.stringify({
            programacion_id: programacionId,
            turno: turno,
            cantidad: parseInt(cantidad) || 0
        })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // Optional: Update total UI
            console.log('Turno updated:', data);
        } else {
            alert('Error: ' + data.message);
            input.value = ''; // Reset
        }
    })
    .catch(error => {
        console.error('Error:', error);
        alert('Error al actualizar turno');
        input.value = ''; // Reset
    });
}

function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            if (cookie.substring(0, name.length + 1) === (name + '=')) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}
