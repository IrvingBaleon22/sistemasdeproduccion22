# V2.6 - Módulos retirados de la interfaz

Se retiraron del menú y Dashboard los módulos:
- Actividades Fuera de Máquina
- Gestión de Operadores

También se eliminaron sus rutas públicas y enlaces de navegación del asistente IA.

Los paquetes Django y sus tablas históricas se conservan en INSTALLED_APPS para no borrar ni alterar datos existentes.
La captura de operador dentro de Programa de Producción se conserva como dato de registro de turno.
