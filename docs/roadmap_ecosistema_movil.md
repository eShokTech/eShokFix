# Ecosistema eShokFix: módulos, interconexiones y aplicación móvil

## Objetivo

Continuar el desarrollo sobre `work/fidelidad` sin reabrir funciones que ya se consideran terminadas. El escritorio y la futura aplicación móvil deben operar como partes de un mismo producto, con reglas de negocio coherentes, permisos consistentes y sincronización controlada.

Este documento es una guía viva de implementación, no una declaración de que cada punto ya está construido.

## Estado observado en el código

La ventana principal actual registra estas vistas:

- Inicio
- Clientes
- Servicios y expedientes
- Inventario
- POS normal
- Reportes
- Configuración
- Centro de garantías
- Caja / corte

La navegación ya conecta algunas acciones entre vistas. Por ejemplo, las notificaciones pueden abrir inventario, servicios, expedientes, caja, clientes o un detalle de garantía. La vista de servicios también integra expedientes, evidencia y línea de tiempo.

La configuración de dependencias observada en `requirements.txt` está centrada en PySide6 y Pillow. No se observa en ese archivo una dependencia de servidor HTTP/API ni un cliente móvil. Antes de elegir un framework para la app, debemos comprobar el resto del repositorio y decidir si el backend compartido vivirá en un servicio independiente o dentro de un proceso separado del escritorio.

## Principios de arquitectura

1. **Una sola fuente de verdad:** las reglas de clientes, órdenes, inventario, cobros, garantías y permisos no deben duplicarse de forma incompatible entre escritorio y móvil.
2. **La UI no contiene las reglas críticas:** ambas interfaces deben invocar servicios de aplicación compartidos o una API que use esos mismos servicios.
3. **Identificadores estables:** cada entidad sincronizable necesita un ID estable; los folios visibles son identificadores humanos, no llaves de sincronización.
4. **Permisos en el servidor:** ocultar un botón no sustituye la autorización de cada operación.
5. **Auditoría:** los cambios importantes deben conservar usuario, fecha, entidad, acción y resultado.
6. **Idempotencia:** reintentar una solicitud móvil no debe duplicar cobros, movimientos de inventario, evidencias ni cambios de estado.
7. **Sin conexión con límites explícitos:** se puede permitir consulta de datos previamente sincronizados y captura local de borradores; las operaciones financieras y otras acciones sensibles requieren validación del servidor antes de considerarse confirmadas.
8. **Compatibilidad incremental:** incorporar la app sin romper el flujo de trabajo de escritorio existente.

## Mapa de interconexiones por implementar o confirmar

| Flujo | Conexión esperada |
|---|---|
| Cliente → equipo → orden | Seleccionar un cliente debe permitir consultar sus equipos y órdenes; no duplicar fichas por capturar el mismo dato desde distintas pantallas. |
| Orden → diagnóstico → evidencia → línea de tiempo | Diagnóstico, fotos, notas, cambios de estado y responsables deben quedar ligados a la misma orden. |
| Orden → piezas → inventario/proveedor/cliente | El origen de cada pieza determina el movimiento de inventario, su costo interno y la cobertura de garantía correspondiente. |
| Orden → POS → cobro → caja → reportes | Cada cobro debe reflejarse una sola vez en la operación financiera y en los reportes relacionados. |
| Entrega → garantía | La garantía debe derivarse de las condiciones guardadas al cerrar/entregar la orden, respetando las reglas configuradas y las piezas aportadas por el cliente. |
| Usuario → rol → permiso | Las mismas capacidades deben aplicarse desde cualquier pantalla y, en el futuro, desde la app móvil. |
| Notificación → destino | Cada notificación debe abrir la entidad correcta mediante su ID estable, tanto en escritorio como en móvil. |
| Escritorio ↔ móvil | Compartir clientes, equipos, órdenes, estados, evidencia, notificaciones y permisos según el rol. Las operaciones sensibles deben confirmarse contra el servidor. |

## Plan de ejecución

### M1. Contrato común de datos y servicios
- Inventariar modelos, servicios de negocio, migraciones y puntos de entrada.
- Identificar operaciones que las vistas ejecutan directamente sobre la base de datos.
- Definir las entidades y comandos que necesitará la app móvil.
- Separar las reglas de negocio de cualquier dependencia visual cuando todavía estén acopladas a la UI.

**Entregable:** mapa real de entidades, servicios reutilizables y brechas de integración.

### M2. API y autenticación para clientes móviles
- Definir autenticación, expiración/revocación de sesión y permisos.
- Diseñar endpoints versionados para lectura y acciones permitidas.
- Añadir validación de entrada, límites de tamaño para archivos y registro de auditoría.
- Evitar exponer directamente la base SQLite al teléfono.
- Mantener el servidor/API desacoplado del ciclo de vida de la ventana Qt.

**Entregable:** API documentada y primeras pruebas de contrato. El framework se elegirá tras confirmar compatibilidad con el entorno actual.

### M3. Diseño de la app móvil
- Flujos iniciales: inicio de sesión, resumen, búsqueda de folios, detalle de orden, historial y captura de evidencia.
- Diseño adaptable a teléfonos, estados de carga/vacío/error y accesibilidad.
- Acciones disponibles según permisos.
- Preparación para notificaciones y sincronización, sin asumir que el móvil será una copia del escritorio.

**Entregable:** sistema visual y prototipo navegable antes de expandir funciones.

### M4. Sincronización y archivos
- IDs estables, versión de registro y marcas de actualización.
- Política de conflictos y reintentos.
- Carga segura de imágenes y metadatos de evidencia.
- Estados claros: pendiente, sincronizado, conflicto y error.
- No confirmar en la UI un cobro o movimiento sensible hasta recibir aceptación del servidor.

### M5. Integración vertical
Validar un flujo completo de punta a punta: abrir una orden desde móvil, consultar sus datos, adjuntar evidencia, sincronizarla y verla desde escritorio con usuario, fecha y vínculo correctos.

### M6. Expansión funcional
Extender a consulta de inventario, notificaciones, tareas, garantías y otras acciones autorizadas. La caja y los cobros móviles se incorporarán solo después de definir controles de seguridad, idempotencia y conciliación.

## Criterios de aceptación

- El escritorio actual continúa funcionando sin cambios regresivos.
- Los servicios de negocio no dependen de widgets Qt para ser reutilizados.
- Las acciones están autorizadas en el servidor, no solo en la interfaz.
- Una solicitud repetida no crea operaciones duplicadas.
- La evidencia queda asociada a la orden correcta y conserva metadatos.
- La app informa cuándo está trabajando con datos locales y cuándo el servidor confirmó un cambio.
- Existen pruebas automatizadas para los contratos y pruebas de flujo real entre las dos interfaces.

## Siguiente trabajo concreto

Completar el inventario del repositorio y convertir el mapa anterior en una lista de tareas por archivo/servicio. Después, implementar el primer vertical de integración móvil: autenticación + consulta de órdenes + lectura de detalle. No empezar por caja ni por sincronización offline completa; primero asegurar el contrato común y una conexión vertical funcional.
