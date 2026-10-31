# Inventario técnico ampliado de eShokFix
Fecha: 2026-10-30
Rama de trabajo: audit/arquitectura-emme-glassui-2026-10-30
Base funcional: checkpoint b372e9ca9a23223aac453d2ed1ced7bf5d9650d5

## 1. Inventario verificable del repositorio

El árbol Git del checkpoint contiene 267 archivos. Es una aplicación de escritorio con múltiples servicios de dominio, vistas especializadas, migraciones y pruebas.

### Aplicación de escritorio
La ventana principal registra nueve vistas en QStackedWidget:
1. Inicio
2. Clientes
3. Servicios/expedientes
4. Inventario
5. POS normal
6. Reportes
7. Configuración
8. Centro de garantías
9. Caja/cortes

También existen vistas y diálogos auxiliares para detalle de corte, tickets cerrados, devoluciones POS, POS técnico y correcciones técnicas, evidencias, línea de tiempo, historial de tickets, notificaciones, administración de usuarios, promociones, reglas comerciales, catálogo de reparaciones y garantías. La existencia de archivos no garantiza que todas las rutas estén accesibles desde la navegación principal.

### Servicios de dominio detectados
Autenticación, usuarios, roles y permisos; clientes, dispositivos y fidelidad; órdenes de servicio, estados y diagnósticos; evidencias y almacenamiento; inventario, tipos de reparación y piezas; POS normal, devoluciones, POS técnico, finalización y correcciones técnicas; finanzas, pagos, movimientos y cortes; promociones y reglas comerciales; garantías y reglas de garantía; notificaciones, reportes, tickets e historial; auditoría, configuración, búsqueda y adaptación de UI; primitivas de sincronización offline.

### Modelos y datos
Hay modelos para clientes, dispositivos, órdenes, evidencias, operaciones financieras, pagos, inventario, notificaciones, promociones, POS reparación, tipos de reparación, garantías y reglas de garantía.

### Migraciones
Hay migraciones SQL numeradas desde 001 hasta 050, con huecos históricos y números repetidos. Los prefijos duplicados visibles incluyen 039 y 043. El runner identifica la migración por número entero, no por nombre único; por eso dos archivos con el mismo número no pueden ejecutarse independientemente con el esquema actual de schema_version. Existe una reconciliación especial de columnas históricas en migrations.py. El workflow de CI omite explícitamente 043_warranty_piece_labor.sql. Esto debe resolverse con pruebas de instalación limpia y actualización desde bases existentes, sin renumerar a ciegas migraciones ya aplicadas.

## 2. Integración móvil: estado real

### Código móvil
mobile/lib/main.dart contiene aproximadamente 1,660 líneas y concentra API cliente, sesión, descubrimiento, almacenamiento, lógica de sincronización y pantallas/widgets. La base local se encuentra en mobile/lib/data/offline_store.dart.

Pantallas/componentes encontrados: SessionGate y LoginScreen; MobileShell; HomeTab; OrdersTab; OrderDetailScreen; panel de acciones; ProfileTab; tarjetas, etiquetas de estado, evidencia, mensajes y campos auxiliares.

La app móvil no está separada todavía en capas feature/data/domain/presentation. La concentración en un único main.dart eleva el riesgo de regresiones y hace más costosa la expansión.

### API real
La API contiene 12 rutas contando health:
- GET /health
- POST /v1/auth/login
- GET /v1/auth/me
- GET /v1/orders
- GET /v1/orders/{order_id}
- GET /v1/orders/{order_id}/evidence
- PATCH /v1/orders/{order_id}/diagnosis
- POST /v1/orders/{order_id}/actions
- GET /v1/sync/status
- POST /v1/sync/push
- GET /v1/sync/pull
- GET /v1/orders/{order_id}/evidence/{evidence_id}/file

No hay endpoints verificados para CRUD de clientes/dispositivos, inventario, POS, caja, garantías, notificaciones, reportes, usuarios, roles, configuración o tickets.

### Inconsistencia de sincronización
- Móvil tiene caché local y cola persistente para service_order_diagnosis y service_order_action.
- La app móvil invoca la cola al fallar por socket/timeout/client exception.
- El endpoint de push rechaza explícitamente todos los eventos como unsupported.
- El servicio Python sync_service.py implementa primitivas outbox/inbox/checkpoints pero no aplica cambios a tablas de negocio.
- El endpoint pull devuelve eventos de la outbox del servidor, pero no hay un flujo de generación de eventos de negocio verificado.
- El identificador esperado por pull es user-{id}, no una instalación registrada; el propio código reconoce que todavía no existe registro de dispositivos.
- Los timers móviles consultan periódicamente cada 5 segundos en home/lista/detalle. No es push en tiempo real.

Por tanto, la cola local no debe presentarse como sincronización offline completa. Hay que completar el protocolo end-to-end y decidir cuáles operaciones son seguras offline.

## 3. Emme: hallazgo importante y corrección

La búsqueda del código ejecutable no encontró un servicio, motor de comandos, integración STT/TTS ni adaptadores de voz de Emme en el checkpoint.

Sin embargo, Emme sí está definida en la guía oficial UIGlass v1. La guía le asigna núcleo visual propio, halo, burbuja Glass, núcleo central púrpura, estados animados y waveform cuando corresponde. También la coloca en la zona central de la navegación: Emme/Search.

Por tanto, la identidad visual y ubicación de Emme están especificadas en el diseño, pero su funcionalidad conversacional/voz no está implementada en el código inspeccionado. No debemos rediseñar su identidad; hay que recuperar e implementar el patrón visual aprobado.

## 4. GlassUI: estado real y brecha

Existe un sistema visual de escritorio amplio: tokens de color, espaciado y tipografía; tema global; AppCanvas; GlassButton, GlassCard, GlassComboBox, GlassDatePicker, GlassDialog, GlassInput, GlassList, GlassMenu, GlassNavigation, GlassTable, GlassToast y otros componentes; navegación, sesión, notificaciones y startup; múltiples pruebas visuales/unitarias.

La guía UIGlass v1 es una especificación oficial y exige respetar los primeros componentes aprobados. Define blanco dominante, lila/púrpura, translucidez, reflejo superior, borde fino, profundidad ligera y animación contenida. No se debe inventar una estética paralela.

La cobertura visual no es uniforme: HomeView contiene estilos locales propios para tarjetas y paneles en lugar de consumir componentes Glass compartidos. Se debe auditar vista por vista y control por control. No se debe reemplazar indiscriminadamente lo que ya cumple el estándar.

En móvil el tema es Material 3 con colores similares, pero no hay una implementación equivalente del lenguaje UIGlass. Hace falta un set de componentes Flutter con comportamiento equivalente, sin sacrificar rendimiento en Android.

## 5. Calidad y automatización

### Pruebas existentes
Hay pruebas Python para auditoría, caja, fidelidad, reglas comerciales, finanzas, inventario, descubrimiento LAN, migraciones, API móvil, servidor API, POS normal, devoluciones, notificaciones, promociones, finalización técnica, piezas, correcciones técnicas, reportes, entrega, sincronización, tickets y garantías.

### CI observado
- Workflow Python instala Python 3.13, dependencias, ejecuta compileall y pytest.
- Workflow Flutter ejecuta flutter analyze y build APK debug.
- El workflow Flutter no ejecuta flutter test.
- No se detectó carpeta mobile/test en el árbol del checkpoint.
- Los workflows no incluyen la rama audit/arquitectura-emme-glassui-2026-10-30 en sus listas de push. Para obtener CI, se deberá abrir PR hacia una rama contemplada o ajustar el workflow deliberadamente.

### Riesgos
1. No hay pruebas Flutter verificadas.
2. No hay pruebas de contrato compartido PC/API/móvil.
3. No hay pruebas end-to-end de offline, reconexión, reinicio y conflicto.
4. La API agrupa todas las rutas en un archivo de más de 600 líneas.
5. El cliente Flutter agrupa la app en un solo archivo de más de 1,600 líneas.
6. El workflow Python omite una migración duplicada por número. Hay que convertir la excepción en un proceso de compatibilidad probado, no quitarla a ciegas.
7. Las acciones sensibles requieren idempotencia consistente y auditoría a nivel de operación de negocio, no solo en el endpoint.

## 6. Matriz de conexión objetivo

| Dominio | Servicio actual | Escritorio | API móvil | Móvil UI | Emme | Sincronización |
|---|---|---|---|---|---|---|
| Clientes/equipos | Sí | Vista | No verificada | No verificada | Pendiente | Pendiente |
| Expedientes/estados | Sí | Vista | Parcial | Parcial | Pendiente | Parcial local, push no aplicado |
| Diagnóstico | Sí | Vista | Sí | Sí | Pendiente | Cola local, push rechazado |
| Evidencias | Sí | Vista | Lectura/metadatos y descarga | Lectura | Pendiente | Subida offline no verificada |
| Inventario/piezas | Sí | Vista/diálogos | No | No | Pendiente | No |
| POS normal/devoluciones | Sí | Vistas | No | No | Pendiente | No |
| POS técnico | Sí | Vista | No | No | Pendiente | No |
| Caja/cortes | Sí | Vistas | No | No | Pendiente | No |
| Garantías | Sí | Vistas | No | No | Pendiente | No |
| Promociones/fidelidad | Sí | Vistas/diálogos | No | No | Pendiente | No |
| Reportes/auditoría | Sí | Vistas | No | No | Pendiente | No |
| Usuarios/permisos | Sí | Vista | Sesión básica | Perfil | Pendiente | Política pendiente |
| Notificaciones | Sí | Componentes/vistas | No | No | Pendiente | No |

"Sí" en servicio o escritorio significa que existen archivos y vistas/servicios. Cada flujo requiere validación de comportamiento, permisos, transacciones y pruebas antes de declararse cerrado.

## 7. Prioridades técnicas revisadas

### P0: conservar base y crear mapa reproducible
Mantener checkpoint intacto. Toda intervención va en rama de auditoría/desarrollo. Capturar baseline de tests y CI. Inventariar flujos y dependencias antes de refactorizar.

### P1: integridad del dominio
Revisar permisos declarados pendientes contra UI, servicio y pruebas. Verificar transacciones financieras, devoluciones, inventario, caja y garantías. Resolver estrategia de migraciones duplicadas con compatibilidad histórica.

### P2: contrato API
Dividir routers por dominio. Definir DTOs, paginación, errores y versiones. Autorización específica por endpoint/acción, no permisos amplios tipo "cualquiera de estos permisos". Emparejamiento y registro de dispositivos. Protección de evidencia y archivos. Canal cifrado remoto, no exponer HTTP LAN directamente.

### P3: cliente Flutter mantenible
Separar API, modelos, repositorios, almacenamiento, sincronización, features y componentes UI. Añadir tests de widgets, repositorios, API y almacenamiento. Establecer componentes UIGlass móviles. Añadir solo módulos móviles que aporten valor al flujo del taller.

### P4: sincronización bidireccional
Outbox móvil y escritorio vinculadas a transacciones de dominio. Inbox del receptor con deduplicación. Pull incremental con cursor real. Device ID de instalación y revocación. Reintentos/backoff, orden causal y resolución explícita de conflictos. Cola de archivos/evidencias con checksum y confirmación. Operaciones financieras offline deshabilitadas hasta tener conciliación y pruebas.

### P5: Emme
Respetar el diseño UIGlass ya definido. Catálogo tipado de intenciones y comandos. Contexto de pantalla y selección activa. STT/TTS desacoplados por plataforma. Ejecutar exclusivamente acciones de dominio registradas. Verificar permisos en backend/servicio. Confirmación obligatoria para cobros, cancelaciones, ajustes, eliminaciones y cambios irreversibles. Vista de confirmación, cancelación, timeouts, auditoría y pruebas sin micrófono. No permitir que el modelo ejecute SQL, shell o clicks libres.

### P6: GlassUI completa
Auditar todas las vistas existentes, empezando por estilos locales. Reutilizar componentes aprobados. Definir equivalentes Flutter con tokens y estados consistentes. Verificar accesibilidad, contraste, escalado, navegación por teclado/táctil y rendimiento.

### P7: beta integrada
CI ejecuta pytest, flutter analyze, flutter test y builds. Pruebas PC/API/móvil y dos instalaciones móviles. Pruebas de desconexión, reinicio, duplicados, conflictos y recuperación. Pruebas de permisos por rol. Pruebas de seguridad, actualización y respaldo/restauración.

## 8. Límites de esta auditoría
Este inventario es exhaustivo a nivel de árbol de archivos y rutas API del checkpoint, pero no es una revisión línea por línea de los 267 archivos ni una prueba de ejecución local. Las conclusiones sobre módulos se deben cerrar con lectura de servicios, vistas, migraciones y pruebas correspondientes. No se declara todavía una beta completa ni se han modificado los módulos de negocio.
