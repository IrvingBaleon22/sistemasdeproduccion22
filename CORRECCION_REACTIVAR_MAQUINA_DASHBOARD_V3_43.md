# Corrección: reactivar máquina desde Dashboard

- Se agregó `paros_maquinaria:activar_maquina` para cerrar el paro abierto mediante POST.
- El botón **Activar máquina** aparece en las tarjetas de máquinas con paro abierto.
- Al cerrar el paro se registra `hasta` con la hora local/aware actual y se recalcula la duración.
- El Dashboard vuelve a evaluar programación y producción: si existe una programación vigente o en proceso, la máquina vuelve a **ACTIVA**.
- Si no existe programación/producción vigente, queda **INACTIVA - Sin producción activa**, que es el comportamiento esperado de la lógica integrada.
