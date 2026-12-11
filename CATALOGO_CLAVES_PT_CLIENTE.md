# Catálogo de Claves PT y cliente automático

Se incorporó al sistema el catálogo maestro entregado para producción:

- **399 Claves PT**.
- Cada Clave PT tiene **descripción** y **cliente asignado**.
- En **Pedidos de Producción → Clave PT**, el usuario selecciona únicamente una de las 399 claves del catálogo.
- El **Cliente** se rellena automáticamente y queda bloqueado para captura manual.
- La relación PT → Cliente también se valida en el backend al guardar el pedido.
- Las claves Microsip que no pertenecen al catálogo PT siguen disponibles en el módulo de Artículos Microsip, pero no aparecen como Clave PT en Pedidos de Producción.

## Ejemplo

`AL060241020` → `ALCOHOLERA PEAD NATURAL 060ML C-24-410` → `KASIRO INGREDIENTS`

`ROCI06545152225` → `ROLL ON PEAD ROSA 225 065GRS C-45-415 CI` → `FRANK POR LABORATORIES`

`TAAL22008186` → `TAPA ALCUZAR PEMD ROJO 186 R-22-400` → `CROMHER DE MEXICO`

## Datos maestros

El archivo `catalogo_pt.py` contiene las 399 relaciones para poder recargar el catálogo en otra base de datos mediante `data_setup.py`.
