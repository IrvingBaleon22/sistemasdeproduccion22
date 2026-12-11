# Lotes en tarjeta, candado de ODF y devolución de materiales

## Qué cambia
1. **Aprovisionamiento de Materiales**: el botón "Elegir lote" abre tarjetas tipo "Microsip Existencias PEPS"
   (almacén, lote, fecha de ingreso, existencia, badge **Stock bajo**, cantidad y botón **Aprovisionar**).
   "Stock bajo" = existencia del lote menor a la cantidad requerida del material.
2. **ODF (Pedidos de Producción)**:
   - Solo el creador o el administrador pueden editarla.
   - Si ya tiene materiales liberados, nadie puede editarla (botón con candado) hasta que el admin devuelva los materiales.
   - Clave PT, cliente y tipo de documento solo los puede cambiar el administrador (validado en servidor).
3. **Administrador**: nuevo botón "Devolver materiales al inventario" (motivo obligatorio). Restituye cada consumo a su lote,
   regresa el aprovisionamiento a borrador, saca la ODF de Programa de Producción y registra la acción en el log.
   No se permite si la ODF ya tiene producción en proceso o terminada.

## Instalación (en tu entorno virtual)
1. Detén el servidor y respalda `db.sqlite3` (RESPALDAR_BD.bat).
2. Copia los archivos sobre tu proyecto SIN reemplazar `db.sqlite3`.
3. `python manage.py migrate`  (aplica pedidos_produccion.0008, aprovisionamiento.0008 y 0009)
4. `python manage.py check`
5. Prueba: usuario creador -> aprovisionar y guardar borrador; admin -> liberar; admin -> devolver; creador -> editar ODF.

Las ODF históricas quedan sin creador: solo el admin puede editarlas.
