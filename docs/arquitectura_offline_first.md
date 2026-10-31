# Arquitectura offline-first de eShokFix

## Estado y objetivo

Este documento fija el objetivo de arquitectura para Desktop y Mobile. No afirma que la sincronización esté implementada: la API móvil v1 actual es principalmente de consulta y requiere una evolución explícita.

**Requisito de producto:** Desktop y Mobile deben poder operar sin internet. Cuando vuelva la conectividad, los cambios pendientes deben sincronizarse de forma segura. La nube coordina, pero no debe ser requisito para la operación local básica del taller.

## Modelo propuesto

- **Desktop:** conserva una base SQLite local y sigue operando si no hay internet.
- **Mobile:** dispone de su propia base de datos local persistente; no depende de llamadas HTTP para mostrar o guardar operaciones cotidianas.
- **Servicio de sincronización:** intercambia cambios entre instalaciones cuando hay conectividad. Debe soportar reintentos, cursor/checkpoint por dispositivo y confirmaciones.
- **Identidad de instalación:** cada instalación tiene un ID estable; cada cambio pendiente tiene un ID de operación globalmente único.
- **Datos y evidencias:** los archivos se guardan localmente primero y se sincronizan con checksum, tamaño y estado explícito. No se eliminan del origen antes de confirmar la recepción.

## Sobre la autoridad de los datos

No se debe tratar la base de datos SQLite de una PC como si fuera un servidor accesible permanentemente ni compartir directamente el archivo SQLite por red.

La estrategia recomendada es **réplicas locales con sincronización de cambios**. Cada cliente aplica cambios locales en transacciones y los registra en una outbox. Al reconectar, transmite operaciones pendientes; el receptor las aplica de forma idempotente y devuelve confirmación. Los cambios recibidos se guardan en una inbox/checkpoint para evitar reprocesarlos.

Una futura cuenta/servicio de sincronización puede actuar como relay duradero entre dispositivos, pero la arquitectura debe permitir seguir trabajando localmente durante una caída de internet.

## Reglas de integridad

1. **Idempotencia:** cada operación tiene un operation_id único y el receptor registra los IDs aplicados. Repetir una solicitud no debe repetir un cobro, venta o movimiento de inventario.
2. **Orden causal:** las operaciones relacionadas deben incluir dependencias o una secuencia por instalación; no aplicar un cierre de reparación antes de la creación de su orden.
3. **Conflictos explícitos:** no usar simplemente “gana el último cambio” para dinero, inventario, garantías ni cierres de órdenes.
4. **Reglas por entidad:** campos descriptivos pueden permitir una resolución más flexible; transacciones financieras y de stock requieren operaciones de negocio inmutables y conciliación.
5. **Auditoría:** registrar usuario, instalación, hora local, hora de recepción, entidad, operación y resultado de sincronización.
6. **Permisos:** validar permisos en el servicio receptor y registrar la identidad del actor; la autorización local offline usa las credenciales y permisos previamente provisionados, con límites documentados.
7. **Privacidad:** no replicar IMEI, notas de contraseña ni otros datos sensibles a móviles o usuarios sin una necesidad y permiso explícitos.
8. **Borrados:** representar eliminaciones mediante tombstones versionados para que un registro borrado offline no reaparezca al sincronizar.

## Modelo mínimo de cambio

Cada cambio sincronizable debería incluir al menos:

- operation_id: UUID idempotente.
- installation_id: instalación que produjo el cambio.
- actor_user_id: usuario responsable.
- entity_type y entity_id.
- operation_type y payload versionado.
- created_at y entity_version o secuencia local.
- schema_version del payload.
- estado local: pendiente, enviado, confirmado o requiere revisión.

Este es un contrato conceptual, no una afirmación de que esas columnas/tablas existan hoy.

## Migraciones de base de datos

La auditoría detectó que app/database/migrations.py identifica migraciones por el número al inicio del nombre, pero hay archivos con números repetidos. Además, .github/workflows/tests.yml omite explícitamente 043_warranty_piece_labor.sql porque repite columnas de otra migración.

Antes de agregar tablas de sincronización:

1. Añadir pruebas que inventaríen números duplicados.
2. Definir una estrategia compatible de identificación única por archivo/migración.
3. Verificar instalaciones nuevas y bases ya existentes.
4. No renumerar migraciones históricas aplicadas sin una estrategia de compatibilidad.
5. Retirar excepciones de CI solo cuando la migración y los esquemas estén reconciliados.

## Secuencia de implementación

### F0. Línea base y esquema
- Identificar rama base y cambios que deben conservarse.
- Probar migración desde base vacía y desde una copia de esquema previo.
- Documentar entidades y operaciones de negocio.

### F1. Fundamento de sincronización
- Definir IDs globales, outbox, inbox, checkpoints y tombstones.
- Implementar servicio de sincronización versionado y autenticado.
- Implementar idempotencia y reintentos con backoff.
- No sincronizar datos sensibles por defecto.

### F2. Réplica móvil
- Agregar base local persistente en Flutter.
- Repositorios locales como fuente de lectura/escritura de la UI.
- Guardado offline de órdenes y cambios autorizados.
- Cola persistente de fotografías/evidencias.

### F3. Réplica Desktop
- Integrar outbox en los servicios de negocio existentes, dentro de las mismas transacciones que sus cambios.
- Aplicar operaciones remotas mediante los servicios de dominio, no con escrituras SQL arbitrarias desde la API.
- Conservar operación local si el servicio de sincronización no responde.

### F4. Integridad y conflictos
- Tests para doble envío, desconexión a mitad de operación, reinicio de app, orden de eventos, conflictos de edición, inventario y cobros.
- Bandeja de conflictos y conciliación auditable.
- Pruebas de evidencias con checksum y recuperación.

### F5. Experiencia y seguridad de producción
- Estado de sincronización visible por registro y globalmente.
- HTTPS para conexiones externas, rotación/revocación de credenciales y gestión segura de tokens.
- Instalación, copias de seguridad, restauración y recuperación de errores.
- Pruebas con dos móviles y una PC, además de pruebas sin internet.

## Criterios de aceptación mínimos

- Crear una orden en Desktop offline y verla en Mobile tras reconectar.
- Crear una orden en Mobile offline y verla en Desktop tras reconectar.
- Repetir la misma carga varias veces sin duplicar órdenes, cobros ni stock.
- Mantener cambios pendientes tras cerrar o reiniciar cada aplicación.
- Conservar fotografías hasta confirmar su recepción.
- No perder datos si internet se cae durante el envío.
- Detectar y presentar conflictos de campos críticos en vez de sobrescribirlos silenciosamente.
- La app debe indicar qué está pendiente, confirmado o requiere intervención.

## No incluido como terminado

La presencia de la API móvil v1 y del cliente Flutter de consulta no significa que existan ya una base local móvil, una outbox/inbox, un servicio relay, sincronización bidireccional ni resolución de conflictos. Cada uno de estos elementos requiere implementación y pruebas propias.
