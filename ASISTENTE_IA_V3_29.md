# Asistente IA Everest — v3.29

## Qué cambia
El asistente deja de depender únicamente de coincidencias por palabras clave. Cuando `OPENAI_API_KEY` está configurada utiliza OpenAI Responses API y puede solicitar, mediante una herramienta de solo lectura, los datos actuales de Everest.

## Datos que puede consultar
- Pedidos de Producción / ODF / Muestras
- Aprovisionamiento y materiales requeridos
- Inventario y lotes PEPS
- Programa y registros de producción por turno
- Paros de maquinaria
- Escrap
- Clientes
- Máquinas
- Moldes
- Artículos Microsip
- Productos PT y especificaciones

Puede cruzar módulos para responder preguntas como "¿qué materiales necesita la ODF T-0001/26 y cuánto tenemos disponible?".

## Seguridad
La herramienta de consulta es de solo lectura y aplica `user_can_access_module()` antes de devolver información. Un usuario sin permiso para un módulo no puede obtener sus datos a través del asistente.

El modelo nunca recibe credenciales de la base de datos ni SQL directo y no puede crear, editar o eliminar registros.

## Configuración
Windows CMD:

```bat
set OPENAI_API_KEY=TU_CLAVE
set OPENAI_MODEL=gpt-5.6-luna
python manage.py runserver
```

PowerShell:

```powershell
$env:OPENAI_API_KEY="TU_CLAVE"
$env:OPENAI_MODEL="gpt-5.6-luna"
python manage.py runserver
```

Si no se configura la clave, el sistema conserva el motor local anterior como respaldo.

## Importante: "aprender" no significa reentrenar
El asistente no copia toda la base de datos a un modelo ni necesita reentrenamiento cada vez que cambia un registro. En cada pregunta consulta los datos actuales autorizados y los usa como contexto. Por eso una nueva ODF, un nuevo inventario o un nuevo registro de producción puede estar disponible inmediatamente.
