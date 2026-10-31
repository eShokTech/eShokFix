# Auditoría arquitectónica y plan de cierre de eShokFix
Fecha: 2026-10-30
Base: checkpoint/comunicacion-movil-escritorio-2026-10-27
Commit base: b372e9ca9a23223aac453d2ed1ced7bf5d9650d5
Rama de trabajo: audit/arquitectura-emme-glassui-2026-10-30

## Alcance y criterio
Esta auditoría inicial se basa en los archivos inspeccionados en el checkpoint. No se declara terminación ni se atribuyen capacidades que no estén demostradas. Cada módulo deberá superar pruebas de servicio, API, UI y flujo integrado antes de marcarse como completo.

## Estado comprobado

### Escritorio
La ventana principal registra vistas para Inicio, Clientes, Servicios, Inventario, POS, Reportes, Configuración, Garantías y Corte de caja. Usa PySide6. La composición principal usa AppCanvas, GlassHeader, GlassMessageBox, GlassStartup, NotificationDock y otros componentes Glass. Servicios refresca su lista cada 3 segundos mientras la vista está activa.

### Móvil
La aplicación Flutter contiene autenticación, restauración de sesión, descubrimiento LAN UDP, listado y detalle de órdenes, edición de diagnóstico, acciones de estado y lectura de evidencias. Tiene almacenamiento local SQLite, caché de órdenes y cola local para diagnóstico y acciones de órdenes. La lista y el detalle consultan periódicamente el servidor. El tema actual es Material 3 con paleta morada y superficies blancas, no una implementación GlassUI completa.

### API y sincronización
La API FastAPI ofrece health, login, me, listado/detalle de órdenes, lectura de evidencia, actualización de diagnóstico y acciones de expediente. El token de acceso tiene vigencia de 12 horas. El servidor local usa HTTP y descubrimiento UDP; no debe exponerse directamente a Internet.

El endpoint POST /v1/sync/push rechaza explícitamente los eventos como unsupported y documenta que los cambios de negocio aún no están conectados a servicios de dominio. app/services/sync_service.py implementa primitivas de outbox/inbox/checkpoints, pero declara que no modifica tablas de negocio. La cola local móvil no constituye sincronización completa.

### Permisos y reglas
Existe catálogo central de permisos para clientes, servicios, POS, POS técnico, inventario, caja, garantías, reportes, auditoría, configuración y administración. El propio catálogo marca varias acciones como pendientes de implementar, por ejemplo descuentos y devoluciones POS, anulación de ventas, reabrir cortes, resolución de garantías, condiciones de garantías, métodos de pago y otras. Debe hacerse una matriz de permisos efectiva por endpoint y por acción de Emme.

### Emme
No se encontró servicio ni integración de voz de Emme en los archivos inspeccionados. El campo de búsqueda de Servicios está expresamente separado de Emme. Emme debe ser un asistente global, con comandos estructurados, permisos y confirmaciones, no un ejecutor libre de clics.

## Brechas prioritarias

1. **Contrato de dominio compartido:** separar/estabilizar servicios de negocio y exponerlos a escritorio, móvil y Emme. Ningún cliente debe duplicar reglas de negocio.
2. **API móvil por módulos:** clientes, dispositivos, expedientes/evidencias, inventario, POS/ventas, caja/cortes, garantías, notificaciones, reportes y configuración, según roles y necesidades móviles aprobadas.
3. **Sincronización real:** registro de dispositivos, identidad estable por dispositivo, pull incremental con cursor, push por lotes, validación de permisos, idempotencia por evento, transacciones, reintentos con backoff, estados visibles, conflictos y resolución auditable. No confirmar eventos que no se hayan aplicado.
4. **Cola offline:** definir operaciones permitidas offline. Evitar cobrar, ajustar stock o cerrar caja offline sin política transaccional explícita. Resolver conflictos de estado y edición concurrente.
5. **Evidencias:** actualmente existe lectura de metadatos. Definir carga/descarga segura, límites, validación de MIME, almacenamiento, miniaturas, permisos y sincronización.
6. **Seguridad de red:** HTTPS o túnel VPN seguro para acceso remoto, emparejamiento de dispositivos, revocación, rotación de tokens, límites de intentos, auditoría y política de expiración. UDP discovery solo para LAN.
7. **Actualización de datos:** reemplazar polling indiscriminado por estrategia centralizada; mantener refresco como fallback y evaluar SSE/WebSocket si el despliegue lo justifica.
8. **Emme:** capa de voz por plataforma, reconocimiento, interpretación a comandos tipados, contexto de pantalla, permisos centrales, confirmación de acciones sensibles, ejecución vía servicios de dominio, respuesta hablada, cancelación, timeout, auditoría y modo accesible sin voz.
9. **GlassUI multiplataforma:** definir tokens de diseño compartidos (color, elevación, transparencia, blur, bordes, radios, espaciado, tipografía, estados y movimiento). Implementar equivalentes nativos Qt y Flutter. No forzar blur pesado en Android de baja capacidad; ofrecer degradación elegante.
10. **Calidad:** pruebas unitarias de servicios, API, migraciones, contrato, widget tests, pruebas de integración PC/API/móvil, pruebas offline/reconexión, permisos, idempotencia, rendimiento, instalación y actualización.

## Plan de ejecución propuesto

### Fase 0: inventario y mapa de dependencias
Inventariar todos los módulos, servicios, repositorios, tablas, migraciones, señales/eventos, permisos y pantallas. Crear matriz módulo x PC x API x móvil x Emme x pruebas. No modificar reglas de negocio durante el inventario.

### Fase 1: estabilización y contratos
Definir servicios de dominio como fuente de verdad, DTO/versionado API, errores normalizados, transacciones e idempotencia. Corregir los permisos de lectura y escritura para que cada endpoint requiera el permiso preciso.

### Fase 2: integración PC-móvil
Completar endpoints y pantallas móviles priorizadas. Conectar evidencias y notificaciones. Asegurar que cambios de una plataforma se reflejen en la otra sin duplicados ni pérdida de datos.

### Fase 3: offline-first
Implementar registro de dispositivos, outbox/inbox real, pull incremental, push seguro, reintentos y resolución de conflictos. Definir explícitamente las acciones que no pueden ejecutarse sin conexión.

### Fase 4: Emme
Crear catálogo de comandos, router de intenciones, contexto de aplicación, política de permisos, confirmaciones, adaptadores de voz para escritorio y móvil, ejecución por servicios de dominio y pruebas de voz/errores.

### Fase 5: GlassUI
Auditar cada widget y pantalla. Crear sistema de diseño común con implementaciones nativas. Revisar estados vacíos, carga, error, hover, focus, disabled, diálogos, tablas, formularios, menús, notificaciones y accesibilidad.

### Fase 6: certificación beta
Pipeline de pruebas y matriz de aceptación. No marcar 100% hasta que cada flujo crítico tenga pruebas reproducibles y pase en PC y Android, incluyendo desconexión, reconexión, permisos y recuperación de errores.

## Criterios mínimos de aceptación
- Un cambio de expediente desde PC aparece en móvil y viceversa.
- Un evento repetido no duplica una transición, pago, venta o movimiento.
- La cola offline muestra pendiente, sincronizado o conflicto de forma honesta.
- Los permisos se verifican en servidor y en la UI; ocultar un botón no sustituye autorización.
- Emme no ejecuta acciones financieras, destructivas o irreversibles sin confirmación explícita.
- Emme utiliza los mismos servicios de dominio y permisos que la interfaz.
- Todas las pantallas usan los tokens y componentes GlassUI definidos para su plataforma.
- Los tests de migraciones, servicios, API, Flutter y flujos integrados pasan.
- La instalación/actualización conserva la base de datos y permite volver al checkpoint.

## Riesgos y límites
- No se debe afirmar que toda la app está al 100% hasta completar el inventario y las pruebas.
- No exponer la API HTTP actual directamente a Internet.
- No ejecutar sincronización de escritura genérica sin validación de dominio y permisos.
- No realizar operaciones financieras offline hasta definir consistencia, conciliación y política de riesgo.
- El checkpoint es inmutable; todos los cambios de esta iniciativa deben quedar en la rama de auditoría/desarrollo.
