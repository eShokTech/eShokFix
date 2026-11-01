# Auditoría de paridad Desktop ↔ Mobile y plan de beta integral

Fecha de auditoría: 2026-11-01  
Rama de trabajo: `beta/mobile-full-parity`  
Base: `feature/offline-first-foundation`  
PR protegido: #9. No fusionar automáticamente.

## Objetivo de entrega

eShokFix Mobile debe permitir operar el taller desde Android con las mismas reglas de negocio, permisos y datos que Desktop. No basta con replicar pantallas ni con mostrar información: cada acción debe ejecutar el mismo servicio de dominio y dejar un resultado verificable en la base compartida.

La beta se considera funcional solo cuando los flujos críticos se prueben en un Android real y se compruebe la consistencia PC ↔ Android.

## 1. Inventario funcional de Desktop

El punto de entrada `app/main.py` registra estas áreas:

| Área Desktop | Capacidades observadas en el código | Requisito Mobile |
|---|---|---|
| Inicio / dashboard | Indicadores y resumen de órdenes | Resumen operativo, alertas y accesos rápidos |
| Clientes | Alta, edición, baja con permiso, búsqueda, dispositivos asociados e historial/último servicio | CRUD completo, búsqueda, ficha, dispositivos y navegación al expediente |
| Servicios | Alta de expediente, búsqueda por folio/cliente/teléfono/IMEI/serie, filtros, estados, expediente, evidencia y línea de tiempo | Alta y gestión completa, adjuntos/fotos, transiciones válidas, historial |
| Inventario | Catálogo, búsqueda SKU/nombre, alta/edición, categorías, entradas/salidas/ajustes, historial de movimientos y semáforo de stock | CRUD, lector SKU/código, movimientos con trazabilidad y alertas |
| Punto de venta normal | Carrito, selección de cliente, pagos divididos, método/moneda/tipo de cambio, referencia, notas, descuentos/fidelidad sujetos a permisos, cierre, ticket, historial y devoluciones | Venta completa, pagos mixtos, ticket, historial y devoluciones |
| POS técnico | Cobro de reparaciones y cierre técnico asociado a órdenes | Cobro y liquidación de reparación con relación al expediente |
| Caja / cortes | Vista de efectivo esperado, entradas/salidas manuales, POS técnico pendiente, historial y creación de corte | Caja completa, movimientos, arqueo, corte histórico y conciliación |
| Reportes | Reportes operativos, financieros, movimientos de caja e inventario | Consultas y filtros equivalentes con permisos |
| Garantías | Centro de garantías, consulta de vigencia y detalle | Consulta, detalle, alta/gestión según las reglas existentes |
| Configuración | Catálogo de reparaciones, garantías, auditoría, tickets, reglas comerciales/fidelidad/crédito, usuarios y permisos, promociones, inventario | Administración móvil con RBAC, no solo lectura |
| Usuarios / permisos | Cambio de usuario, gestión de cuentas y control por permisos | Roles y permisos idénticos a Desktop |
| Notificaciones | Bandeja, no leídas, popups y navegación a órdenes, clientes, caja, inventario y garantías | Centro de notificaciones y destinos equivalentes |

### Hallazgos de fidelidad en Desktop

- El POS normal ya tiene servicios de dominio para preparar y finalizar ventas, métodos de pago, monedas/tipo de cambio, permisos, tickets, historial y devoluciones.
- Algunas acciones del POS visual (por ejemplo cambiar/estacionar tickets, eliminar ticket pendiente y reimprimir desde ciertos botones) contienen mensajes de “aquí se…” y no deben presentarse como funciones terminadas sin revisar su servicio correspondiente.
- El módulo de caja usa servicios reales para movimientos, cortes, resúmenes, historial y POS técnico pendiente.
- Configuración contiene secciones administrativas separadas; no se debe reducir a una pantalla genérica.

## 2. Estado real de Mobile en la rama de partida

| Componente | Estado observado | Brecha |
|---|---|---|
| Inicio de sesión | Login HTTP contra `/v1/auth/login` | Falta autorización/registro de dispositivo independiente de la sesión de usuario |
| Restauración | `SessionGate._restoreSession` recupera token y llama `/v1/auth/me`; con red caída puede entrar usando perfil cacheado hasta 30 días | Contradice el requisito: al iniciar proceso nuevo debe pedir usuario y contraseña; los 30 días pertenecen a autorización de dispositivo/licencia, no a sesión abierta |
| Dispositivo/licencia | No se observa endpoint de enrolamiento, renovación, revocación ni heartbeat de dispositivo en el router móvil | Implementar registro firmado por servidor, expiración, heartbeat, revocación y estado de licencia |
| Servicios | Lista, detalle, evidencia, edición de diagnóstico y acciones de orden | Faltan alta completa, cliente/dispositivo, evidencias offline, timeline y cobertura total de transiciones |
| Offline | SQLite cachea órdenes y tiene cola genérica; la sincronización móvil solo despacha diagnóstico y acciones de orden | No hay escrituras offline generales ni sincronización de ventas/caja/inventario/clientes |
| POS | No hay módulo ni endpoints móviles de ventas | Falta flujo comercial completo y backend de dominio |
| Caja | No hay módulo ni endpoints móviles de caja | Falta movimientos, arqueo, cortes y conciliación |
| Inventario | No hay módulo ni endpoints móviles de catálogo/movimientos | Falta catálogo, CRUD, stock y libro de movimientos |
| Clientes | No hay módulo ni endpoints móviles de clientes/dispositivos | Falta CRUD y relación con órdenes |
| Reportes | No hay módulo ni endpoints móviles de reportes | Falta paridad de consultas |
| Garantías | No hay módulo ni endpoints móviles de garantías | Falta centro y detalle |
| Configuración / usuarios | No hay módulos administrativos móviles | Falta RBAC completo y configuración |
| Impresión | `pubspec.yaml` no declara integración de impresoras | Falta capa de impresión Bluetooth/USB, perfiles y pruebas de modelos |
| Periféricos | No hay integración móvil observada para lectores | Falta compatibilidad de escáner HID/Bluetooth/USB |
| CI | Debe validarse Flutter analyze, pruebas, build APK y pruebas Python de API/servicios | La APK no se considera beta hasta checks verdes y prueba física |

## 3. API móvil existente

En `app/api/mobile_api.py` se observan estas rutas:

- `GET /health`
- `POST /v1/auth/login`
- `GET /v1/auth/me`
- `GET /v1/orders`
- `GET /v1/orders/{order_id}`
- `GET /v1/orders/{order_id}/evidence`
- `PATCH /v1/orders/{order_id}/diagnosis`
- `POST /v1/orders/{order_id}/actions`
- `GET /v1/sync/status`
- `POST /v1/sync/push`
- `GET /v1/sync/pull`
- `GET /v1/orders/{order_id}/evidence/{evidence_id}/file`

No se observan rutas móviles para ventas, pagos, caja, inventario, clientes, dispositivos, reportes, garantías, configuración, usuarios ni impresoras. La API de sync no debe considerarse sincronización de dominio completa hasta que acepte y aplique de forma segura los eventos de cada módulo.

## 4. Regla correcta de acceso y licencia

Separar cuatro conceptos:

1. **Cuenta:** usuario, contraseña, estado y permisos.
2. **Dispositivo autorizado:** instalación Android registrada por el servidor, con ID estable, credencial revocable y vencimiento vinculado a la licencia.
3. **Sesión interactiva:** cada arranque en frío de la app pide usuario y contraseña. No restaurar automáticamente el usuario anterior ni saltar el login.
4. **Datos offline:** pueden conservarse localmente y consultarse tras autenticar al usuario en ese dispositivo autorizado, dentro de la política de licencia y de frescura de datos.

Flujo esperado:
- Primer uso: login online, el servidor valida cuenta/licencia y registra el dispositivo.
- Aperturas posteriores: mostrar login siempre. Al autenticar, el servidor reconoce el dispositivo autorizado y no solicita enrolamiento repetido.
- Heartbeat: renovar la autorización de dispositivo antes del vencimiento, por ejemplo cada 30 días o conforme a la licencia. No es una sesión abierta.
- Sin red: permitir el acceso local solo después de credenciales verificadas localmente de forma segura y autorización de dispositivo vigente; si no existe una validación local segura de credenciales, no simular que el login fue validado.
- 401/403, revocación, licencia vencida o cambio de estado de cuenta: bloquear las acciones y aplicar la política explícita de solo lectura/bloqueo, sin resucitar tokens viejos.
- Cerrar sesión elimina la sesión interactiva, no la autorización del dispositivo.

No guardar contraseñas en texto claro. Los tokens de sesión deben ser de corta duración y no servir como autorización de dispositivo a 30 días.

## 5. Plan de seis fases hasta beta

### Fase 1. Auditoría y cimientos
- Completar el inventario de servicios de dominio, permisos, modelos y rutas de Desktop.
- Definir contratos API por módulo reutilizando servicios de dominio existentes.
- Corregir separación sesión/dispositivo/licencia y añadir pruebas de arranque en frío, cierre, re-login, expiración y revocación.
- Mantener rama aislada y PR revisable.

**Aceptación:** matriz Desktop ↔ API ↔ Mobile con cada función marcada implementada, pendiente o bloqueada; login no se restaura automáticamente.

### Fase 2. Operación técnica
- Clientes, dispositivos, órdenes, alta de servicio, expediente, diagnóstico, acciones, evidencia, timeline y garantías.
- Permisos comprobados en servidor y en UI.
- Caché local de lectura y escrituras offline seguras para entidades técnicas.

**Aceptación:** crear y completar un expediente desde Android y verlo actualizado en Desktop sin pérdida de campos ni permisos.

### Fase 3. Inventario y POS
- Catálogo y categorías, SKU/código de barras, stock y libro de movimientos.
- Carrito, cliente, impuestos/reglas comerciales existentes, descuentos autorizados, métodos y monedas, pagos divididos, referencias y recibos.
- Devoluciones/reembolsos con operaciones financieras compensatorias e idempotencia.
- POS técnico ligado al expediente.

**Aceptación:** venta, cobro, movimiento de inventario y devolución conciliados en Desktop; ninguna operación financiera duplicada por reintentos.

### Fase 4. Caja, reportes y administración
- Entradas/salidas, vista de efectivo, cortes, arqueo, historial y conciliación.
- Reportes de venta/caja/inventario y garantías.
- Configuración, promociones, catálogo de reparaciones, reglas comerciales, tickets, usuarios, roles, permisos y auditoría.

**Aceptación:** los totales y permisos coinciden con Desktop usando la misma base de pruebas.

### Fase 5. Offline-first y periféricos
- SQLite por dominios, outbox/inbox transaccional, IDs de instalación/evento, idempotencia, cursores, backoff y resolución de conflictos.
- No sincronizar finanzas mediante “última escritura gana”; ventas/pagos/caja son eventos inmutables con reversos/conciliación.
- Impresión por Bluetooth Classic/BLE según impresora, y USB OTG con permisos Android y transporte compatible.
- Perfiles de impresora, ancho 58/80 mm, ESC/POS cuando el equipo lo soporte, logo, prueba, reimpresión e historial.
- Escáner HID por Bluetooth/USB y entrada por cámara si se decide incluirla.

**Aceptación:** pruebas de pérdida de red, reconexión, duplicados, conflictos y apagado de PC; impresión física y lectura de códigos en equipos reales.

### Fase 6. Beta integral
- CI: pytest, compileall, Flutter analyze, Flutter tests y build APK.
- Migración de base vacía y base existente en copia de prueba.
- Matriz de pruebas en Windows + Android.
- Revisión de permisos, errores, logs, seguridad, respaldo y recuperación.
- Publicar APK con changelog, límites conocidos y guía de instalación/pruebas.

**Aceptación:** no declarar beta funcional hasta que todos los flujos críticos estén probados físicamente. Si una función no está lista, se marca claramente como no disponible y no se simula éxito.

## 6. Reglas de ingeniería no negociables

- Reutilizar servicios de dominio Desktop desde la API; no duplicar reglas de precios, stock, pagos o garantías en endpoints.
- La API debe validar permisos en servidor en cada operación.
- Toda mutación crítica usa transacción de base de datos e idempotency key.
- No enviar secretos, IMEI ni notas privadas a vistas/listados si no son necesarios.
- No exponer la API LAN directamente a Internet.
- No reportar una operación como sincronizada hasta que el servidor confirme su aplicación.
- Los datos financieros no se borran ni sobrescriben: se revierten y auditan.
- Los tests de integración usan una copia de la base, nunca los datos reales del taller.

## 7. Referencias de código auditadas

- `app/main.py`: registro de módulos Desktop.
- `app/views/clients_view.py`
- `app/views/services_view.py`
- `app/views/inventory_view.py`
- `app/views/normal_pos_view.py`
- `app/views/cash_cut_view.py`
- `app/views/reports_view.py`
- `app/views/warranty_center_view.py`
- `app/views/config_view.py`
- `app/services/normal_pos_service.py`
- `app/services/cash_cut_service.py`
- `app/api/mobile_api.py`
- `mobile/lib/main.dart`
- `mobile/lib/data/offline_store.dart`
- `mobile/pubspec.yaml`
- `docs/PLAN_PRUEBAS_BETA_OFFLINE_FIRST.md`

## Avance de implementación al 2026-11-01

### Fase 1: autenticación y autorización del dispositivo
- [x] ID persistente de instalación en Android Secure Storage.
- [x] Solicitud de credenciales en cada arranque en frío.
- [x] Registro/renovación técnica de dispositivo por 30 días al iniciar sesión.
- [x] Token vinculado al dispositivo y validación de expiración/revocación en cada petición autenticada.
- [x] Migración 051_mobile_device_authorization.sql.
- [ ] Validación automatizada completa y prueba física PC ↔ Android.
- [ ] Integración con licencia comercial y política de cantidad de dispositivos.

### Fase 2: primera expansión de consulta técnica
- [x] Listado y búsqueda paginada de clientes.
- [x] Ficha de cliente con sus equipos activos.
- [x] Listado de equipos con datos no sensibles.
- [x] Detalle de equipo con IMEI/serie solo en consulta específica; nunca se entrega la nota de contraseña desde la API móvil.
- [x] Línea de tiempo de estados del expediente.
- [x] Pruebas añadidas para privacidad de listas y timeline.
- [ ] Alta/edición/archivo de clientes y equipos desde Android.
- [ ] Captura de evidencia desde cámara/galería y carga segura al servidor.
- [ ] Consulta y operación del centro de garantías.
- [ ] Pantallas móviles conectadas a estos endpoints.

### Estado real
Los endpoints de clientes, equipos y timeline ya están en app/api/mobile_api.py. Esto no significa que las pantallas Android estén conectadas ni que la fase técnica esté terminada. POS, inventario, caja, reportes, administración, sincronización de escritura y periféricos siguen pendientes. No distribuir como beta funcional hasta ejecutar CI y pruebas reales en el A26 5G y validar los datos compartidos con Desktop.
