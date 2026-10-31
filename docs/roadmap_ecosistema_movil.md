# Ecosistema eShokFix: módulos, interconexiones y app móvil

## Objetivo

Continuar el desarrollo sobre `work/fidelidad` sin reabrir funciones que ya se consideran terminadas. Desktop y Mobile deben operar como partes de un mismo producto, con reglas de negocio coherentes, permisos consistentes y sincronización controlada.

Este documento es una guía viva, no una declaración de que cada punto ya esté construido.

## Estado observado

La ventana principal registra vistas de inicio, clientes, servicios/expedientes, inventario, POS normal, reportes, configuración, centro de garantías y caja/corte. Existen servicios para órdenes, diagnósticos, evidencias, permisos, autenticación y notificaciones que deben reutilizarse.

La rama `work/mobile-api-v1` añade una API FastAPI versionada y un cliente Flutter inicial de consulta. Esa versión no debe confundirse con la app completa ni con la sincronización offline-first.

## Principios de arquitectura

1. Una sola fuente coherente de reglas de negocio para clientes, órdenes, inventario, cobros, garantías y permisos.
2. La UI no contiene reglas críticas; ambas interfaces deben usar servicios de dominio o una API que los invoque.
3. Identificadores estables para sincronización; los folios visibles son identificadores humanos, no llaves de sincronización.
4. Los permisos se validan en cada operación, no solo ocultando botones.
5. Auditoría de cambios importantes con usuario, fecha, entidad, acción y resultado.
6. Idempotencia para que los reintentos no dupliquen cobros, inventario, evidencias ni cambios de estado.
7. Desktop y Mobile operan sin internet con almacenamiento local persistente.
8. Compatibilidad incremental: integrar la app sin romper el flujo de escritorio existente.

## Mapa de interconexiones

| Flujo | Conexión esperada |
|---|---|
| Cliente → equipo → orden | Consultar clientes, equipos y órdenes sin duplicar fichas. |
| Orden → diagnóstico → evidencia → línea de tiempo | Mantener todo ligado a la misma orden y conservar autoría. |
| Orden → piezas → inventario/proveedor/cliente | El origen de cada pieza determina movimientos, costo y garantía. |
| Orden → POS → cobro → caja → reportes | Cada cobro se refleja una sola vez en finanzas y reportes. |
| Entrega → garantía | La garantía deriva de las condiciones guardadas al cerrar/entregar la orden. |
| Usuario → rol → permiso | Aplicar las mismas capacidades desde escritorio y móvil. |
| Notificación → destino | Abrir la entidad correcta mediante ID estable. |
| Escritorio ↔ móvil | Compartir datos y cambios permitidos mediante sincronización, no acceso directo al archivo SQLite. |

## Fases de ejecución

### M1. Contrato común de datos y servicios
- Inventariar modelos, servicios, migraciones y puntos de entrada.
- Identificar operaciones que las vistas ejecutan directamente sobre la base de datos.
- Definir entidades y comandos que necesita Mobile.
- Separar reglas de negocio de dependencias visuales cuando estén acopladas.

**Entregable:** mapa de entidades, servicios reutilizables y brechas confirmadas.

### M2. API y autenticación
- Definir autenticación, expiración/revocación y permisos.
- Versionar endpoints para lectura y acciones permitidas.
- Validar entradas, tamaños de archivos y auditoría.
- Evitar exponer directamente SQLite al teléfono.
- Desacoplar el servidor del ciclo de vida de la ventana Qt.

### M3. App móvil
- Flujos: inicio de sesión, resumen, búsqueda de folios, detalle, historial y evidencia.
- Estados de carga, vacío, error y modo offline.
- Acciones según permisos.
- Preparación para sincronización sin asumir que el móvil será una copia del escritorio.

### M4. Sincronización y archivos
- IDs estables, versiones de registro, outbox/inbox y checkpoints.
- Política de conflictos, reintentos y deduplicación.
- Carga segura de imágenes y metadatos.
- Estados: pendiente, sincronizado, conflicto y error.
- No mostrar como confirmado un cobro o movimiento sensible hasta que se complete la validación requerida.

### M5. Integración vertical
Validar un flujo completo: abrir o crear una orden desde móvil, registrar cambios, adjuntar evidencia, sincronizar y comprobar que escritorio muestra los datos correctos con usuario, fecha y vínculo.

### M6. Expansión funcional
Extender a inventario, notificaciones, tareas, garantías y otras acciones autorizadas. Caja y cobros móviles se habilitan después de definir controles de seguridad, idempotencia y conciliación.

## Criterios de aceptación

- Desktop continúa funcionando sin regresiones.
- Los servicios de negocio no dependen de widgets Qt para ser reutilizados.
- Las acciones se autorizan en el servicio, no solo en la interfaz.
- Las solicitudes repetidas no generan operaciones duplicadas.
- La evidencia queda asociada a la orden correcta y conserva metadatos.
- La app indica cuándo usa datos locales y cuándo el cambio está confirmado.
- Existen pruebas automatizadas de contrato y pruebas de flujo entre ambas interfaces.

## Siguiente trabajo concreto

Consolidar el inventario por archivo/servicio, resolver primero la estrategia de migraciones, y después implementar sincronización y persistencia local por etapas. No iniciar caja ni cobros offline hasta que idempotencia, conflictos y conciliación tengan pruebas.
