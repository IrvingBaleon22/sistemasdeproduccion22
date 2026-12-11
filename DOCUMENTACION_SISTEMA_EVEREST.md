# Sistema de Producción Everest — Documentación técnica y operativa

**Versión:** 3.26 UX / Reportes / Usuarios / Power BI  
**Copyright:** © 2026 Sistema de Producción Everest desarrollado por IBN SOLUTIONS SOFTWARE

## 1. Propósito

Sistema web Django para controlar el flujo de pedidos, materiales, aprovisionamiento, producción, paros, scrap, catálogos y análisis.

## 2. Flujo funcional principal

`Artículos Microsip → Pedido de Producción → ODF → Aprovisionamiento → Liberación de materiales → Programa de Producción → Registro por turno → Indicadores / IA / Power BI`

La ODF se puede programar cuando existe un aprovisionamiento liberado/completo. La programación se ordena por fecha requerida, inicio, término e ID. Al modificar fechas, la prioridad visible se recalcula en la consulta.

## 3. Módulos

- **Pedidos de Producción:** ODF y Muestras, folios automáticos, Clave PT escribible, autocompletado de descripción/cliente y especificaciones.
- **Aprovisionamiento:** materiales requeridos, PEPS, lotes, existencias, guardado pendiente y liberación.
- **Programa de Producción:** programación por ODF liberada, fechas editables, prioridad, turnos y producción real.
- **Paros de Maquinaria:** registro, ODT, validación, categoría, área y turno.
- **Escrap:** registro de scrap con ODF de origen.
- **Alta de Productos y Especificaciones:** especificaciones técnicas por PT/máquina.
- **Artículos Microsip:** catálogo maestro.
- **Clientes:** catálogo de clientes.
- **Máquinas:** catálogo de máquinas.
- **Moldes:** inventario/catálogo editable.
- **Reportes:** exportación XLSX y API JSON para Power BI.
- **Asistente IA:** análisis de información disponible en el sistema.

## 4. Usuarios y permisos

El usuario `admin` o cualquier usuario con `is_staff=True` puede abrir **Usuarios** y crear cuentas mediante el formulario estándar de Django.

Los usuarios normales pueden iniciar sesión y consultar los registros operativos. Las consultas de los módulos no filtran por el usuario que creó el registro; por tanto, los registros son compartidos entre usuarios autenticados.

> Recomendación futura: implementar permisos por módulo/acción (consulta, captura, aprobación, administración) si se necesita segregación de funciones.

## 5. Navegación y UX/UI

Cada pantalla autenticada incorpora acceso visible a **Inicio**. El encabezado muestra breadcrumbs y acciones contextuales. Se añadieron botones de exportación Excel por módulo, diseño responsive y estados visuales consistentes.

## 6. Exportación Excel

Los reportes se generan como `.xlsx` mediante `openpyxl`. El centro de reportes está en `/reportes/`.

Reportes disponibles:

- Pedidos
- Aprovisionamientos
- Materiales de aprovisionamiento
- Programa de producción
- Producción por turno
- Paros
- Scrap
- Especificaciones PT
- Artículos
- Clientes
- Máquinas
- Moldes
- Existencias PEPS

La exportación se ejecuta sobre los registros existentes en la base de datos al momento de solicitarla.

## 7. Power BI

El sistema expone un endpoint JSON de lectura:

`/api/powerbi/data/?token=TU_TOKEN`

Configurar en el servidor la variable de entorno:

`POWERBI_API_TOKEN=un_token_largo_y_aleatorio`

Power BI Desktop puede consumir el endpoint mediante el conector **Web**. Para Power BI Service y actualización programada, el endpoint debe ser accesible de forma segura desde el servicio. Si la aplicación está en una red privada `192.168.x.x`, se requiere publicar un endpoint HTTPS accesible o utilizar un **On-premises data gateway**.

### Seguridad Power BI

- No colocar el token en el código fuente.
- Usar HTTPS en producción.
- Usar un token largo y aleatorio.
- No compartir el token en repositorios.
- Si el token se compromete, reemplazarlo y reiniciar el servicio.

## 8. Instalación / actualización

1. Respaldar `db.sqlite3`.
2. Reemplazar los archivos del proyecto.
3. Instalar dependencias:

```bash
pip install -r requirements.txt
```

4. Aplicar migraciones:

```bash
python manage.py migrate
```

5. Comprobar configuración:

```bash
python manage.py check
```

6. Arrancar:

```bash
python manage.py runserver
```

Para producción no usar `runserver`; utilizar un servidor WSGI/ASGI apropiado.

## 9. Base de datos y respaldos

La versión actual utiliza SQLite. Antes de cualquier parche estructural:

```text
1. detener escritura/servicio
2. copiar db.sqlite3
3. aplicar migraciones
4. ejecutar python manage.py check
5. probar login y módulos críticos
6. validar pedidos → aprovisionamiento → programación
```

Para crecimiento multiusuario intensivo, evaluar PostgreSQL.

## 10. Procedimiento para futuros parches

Cada parche debe:

- Incrementar versión.
- Documentar causa y solución.
- Crear migración si cambia el esquema.
- No modificar datos productivos sin respaldo.
- Mantener compatibilidad con registros existentes.
- Ejecutar `python manage.py check`.
- Verificar ZIP (`unzip -t` en el paquete distribuido).
- Registrar cambios en `CHANGELOG.md`.

## 11. Diagnóstico rápido

### ODF no aparece para programar
Verificar:

- Pedido existe.
- Aprovisionamiento está asociado al pedido.
- Estado del aprovisionamiento es `completo`.
- `completo=True`.
- No existe ya una programación para el pedido.

### Existencia insuficiente
Verificar:

- Clave del material.
- Unidad de medida.
- Stock Microsip.
- Lotes PEPS.
- Cantidad requerida.

### Descripción no aparece al escribir Clave PT
Verificar que la clave exista en `ArticulosMicrosip`. El endpoint de búsqueda es `/pedidos_produccion/ajax/articulo-clave/`.

### Power BI no conecta
Verificar:

- `POWERBI_API_TOKEN` configurado.
- URL accesible desde el cliente Power BI.
- HTTPS en producción.
- Firewall / gateway.
- Token correcto.

## 12. Mejoras futuras recomendadas

1. Migrar SQLite a PostgreSQL para concurrencia.
2. Implementar RBAC por módulo y acción.
3. Auditoría transversal de altas, cambios y eliminaciones.
4. Versionado de programación y bitácora de cambios de fechas/prioridades.
5. Integración formal con Microsip mediante API/BD autorizada si existe.
6. Dashboard ejecutivo con OTIF, OEE, cumplimiento, scrap, paros y consumo de materiales.
7. Pruebas automatizadas de flujo ODF → aprovisionamiento → producción.
8. CI/CD para validar cada parche antes de liberarlo.
9. Gestión de secretos mediante variables de entorno o un secret manager.
10. Backups automáticos y política de recuperación.
