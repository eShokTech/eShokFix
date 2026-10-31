# Cierre de auditoría técnica y criterios de liberación

**Proyecto:** eShokFix escritorio + móvil  
**Rama:** `audit/arquitectura-emme-glassui-2026-10-30`  
**Checkpoint protegido:** `b372e9ca9a23223aac453d2ed1ced7bf5d9650d5`  
**Fecha:** 2026-10-30

## 1. Dictamen

La auditoría está cerrada como diagnóstico arquitectónico. La actualización NO está certificada como funcional al 100% ni lista para producción. La revisión remota del repositorio no sustituye la ejecución local, las pruebas sobre una base de datos real ni la validación física de Android, micrófono, cámara y audio.

No se debe fusionar esta rama a producción hasta completar los criterios de liberación de este documento.

## 2. Estado comprobado

| Área | Estado comprobado | Consecuencia |
|---|---|---|
| Checkpoint | Rama independiente y commit identificado | Se conserva como punto de retorno inmutable |
| Escritorio | 9 vistas principales registradas y múltiples vistas auxiliares | Verificar navegación, permisos y acceso a cada flujo |
| Dominio | Más de 30 servicios identificados | La existencia de servicios no prueba integración completa |
| API móvil | 12 rutas contando health | Cobertura móvil parcial, centrada en autenticación y órdenes |
| Sync push | El endpoint rechaza eventos como no soportados | No anunciar sincronización bidireccional terminada |
| Sync pull | Usa ámbito derivado del usuario, sin registro de instalación verificado | Falta identidad estable de dispositivo |
| Flutter | `mobile/lib/main.dart` concentra API, sesión, descubrimiento, sync y pantallas (~1,660 líneas) | Refactor por capas, sin reescritura masiva |
| GlassUI escritorio | Guía oficial y componentes aprobados presentes | Auditar vistas y reutilizar componentes existentes |
| GlassUI móvil | Tema Material 3, sin equivalencia completa con UIGlass | Crear tokens y componentes Flutter propios |
| Emme | Núcleo visual descrito en UIGlass | El motor de voz y ejecución de comandos no está integrado |
| Migraciones | Prefijos duplicados 039 y 043 | Corregir estrategia sin reescribir historial a ciegas |
| CI Python | Workflow habilitado en rama de auditoría; ejecución pendiente en el último sondeo | No declarar verde hasta conclusión exitosa |
| CI Flutter | Workflow habilitado; ejecución pendiente en el último sondeo | Añadir y ejecutar pruebas Flutter |

## 3. Integraciones de negocio que deben cerrarse

### 3.1 Venta de mostrador

Flujo objetivo:

1. POS valida productos activos, precios y existencias.
2. Se calcula subtotal, descuentos autorizados y total.
3. Se validan pagos, moneda, tipo de cambio, recibido y cambio.
4. En una sola transacción se crea operación financiera, pagos, movimientos de caja y detalle de venta.
5. Se descuenta inventario y se registra movimiento de inventario.
6. Se genera ticket y auditoría.
7. El corte de caja y los reportes leen exactamente los mismos movimientos.

**Pruebas obligatorias:** venta pagada con efectivo, pago mixto, cambio, producto sin inventario, stock insuficiente, error a mitad de operación con rollback, doble envío/idempotencia y conciliación contra corte.

### 3.2 Devoluciones

Flujo objetivo:

1. Localizar venta cerrada original.
2. Calcular cantidades todavía devolvibles.
3. Exigir motivo y autorización.
4. Registrar operación de devolución y salida de caja.
5. Registrar líneas devueltas y reintegrar existencias solo cuando corresponda.
6. Mantener intacto el registro histórico de la venta original.
7. Reflejar devolución en reportes y corte.

**Riesgo a validar:** concurrencia o doble solicitud de devolución. La comprobación de cantidad disponible debe ocurrir dentro de la misma transacción que inserta la devolución.

### 3.3 Orden de servicio y reparación

Flujo objetivo:

Cliente → dispositivo → orden → diagnóstico → presupuesto/autorización → anticipo/pagos → piezas y consumibles → asignación técnica → evidencias → reparación → control de calidad → entrega/finalización → garantía → ticket e historial.

Cada transición debe validar estado anterior, permiso, actor, fecha, evidencia requerida y efecto financiero/inventario. La app móvil debe invocar los mismos servicios de dominio que escritorio, no duplicar reglas en Flutter.

### 3.4 Inventario

El inventario debe tener un libro de movimientos consistente para entradas, compras, ajustes, ventas, devoluciones, consumo en reparación y cancelaciones autorizadas. Ninguna vista debe modificar stock por su cuenta. Los movimientos deben quedar asociados a un origen rastreable y ejecutarse dentro de la transacción del proceso que los provoca.

### 3.5 Caja y finanzas

Operaciones financieras, pagos, movimientos de caja y cortes deben compartir una única fuente de verdad. Validar apertura/cierre, arqueo, diferencias, métodos de pago, monedas, cancelaciones, devoluciones y permisos de reapertura. Las acciones financieras no deben ejecutarse desde comandos de IA sin confirmación explícita.

## 4. Aplicación móvil: contrato de integración

La API actual cubre autenticación, consulta de órdenes, detalle, evidencias, diagnóstico, acciones y primitivas de sync. No se verificó cobertura de CRUD de clientes/dispositivos, inventario, POS, caja, cortes, garantías, notificaciones, reportes, usuarios, roles ni configuración.

Antes de ampliar pantallas, definir contratos versionados y permisos específicos por operación. Evitar permisos amplios del tipo “cualquiera de estos permisos” para endpoints que cambian datos.

### Sincronización offline-first requerida

- Identificador persistente por instalación/dispositivo, revocable.
- Outbox durable, con UUID por evento y escritura atómica junto con la mutación local.
- Inbox del servidor con restricción única para idempotencia.
- Cursor de pull estable por dispositivo y paginación.
- Reintentos con backoff y estados visibles.
- Resolución explícita de conflictos por tipo de entidad.
- Registro de auditoría de origen y usuario.
- Política de datos sensibles y borrado remoto de sesión.
- Reglas que impidan operaciones financieras offline no conciliables.

El endpoint push actual rechaza los eventos. Por tanto, la cola local no debe presentarse como sincronización completa.

### Refactor Flutter seguro

Separar gradualmente:
- `core/network`: cliente HTTP, errores, autenticación y descubrimiento LAN.
- `core/storage`: almacenamiento seguro y base local.
- `core/sync`: outbox, inbox, cursor y reconciliación.
- `features/auth`, `features/orders`, `features/evidence`, `features/profile`.
- `design_system`: tokens UIGlass, superficies, botones, inputs, cards, estados y navegación.

Mantener contratos actuales durante el refactor y cubrir cada extracción con pruebas. No reemplazar todo `main.dart` en un solo cambio.

## 5. Emme: arquitectura segura de voz

Emme debe ser una capa de interacción que orquesta servicios existentes. No debe implementar reglas comerciales paralelas ni tener acceso arbitrario a SQL, terminal, archivos o automatización libre de clics.

Arquitectura propuesta:

1. **Entrada:** pulsar para hablar como opción predeterminada; escucha continua solo con consentimiento visible.
2. **STT:** adaptador intercambiable para escritorio y Android.
3. **Comprensión:** clasificador/intérprete que produce una intención tipada y parámetros validados.
4. **Registro de comandos:** catálogo explícito de comandos permitidos, esquema, permisos, riesgo y confirmación requerida.
5. **Autorización:** mismo servicio de roles/permisos que la interfaz.
6. **Confirmación:** vista previa antes de acciones financieras, destructivas o irreversibles.
7. **Ejecución:** invocar servicios de dominio compartidos.
8. **Respuesta:** TTS y feedback visual/estado del núcleo Emme.
9. **Auditoría:** registrar usuario, intención, parámetros normalizados, resultado y confirmación, sin guardar audio sensible por defecto.

### Primer catálogo recomendado

- Consultas: buscar orden, consultar estado, buscar cliente, consultar stock, resumen de caja.
- Navegación: abrir módulo permitido, enfocar búsqueda.
- Operaciones reversibles: agregar nota o actualizar diagnóstico si el permiso lo permite.
- Operaciones con confirmación: cambiar estado, registrar pago, finalizar venta, devolución, ajuste de inventario.
- Prohibido sin intervención humana: borrar datos, cancelar operaciones financieras, cerrar/reabrir caja o ejecutar acciones fuera del catálogo.

Emme debe funcionar inicialmente en modo consulta y navegación; después habilitar mutaciones de bajo riesgo y finalmente acciones críticas con confirmación. La interfaz debe conservar el núcleo, halo, burbuja Glass, estados y waveform definidos por UIGlass v1.

## 6. GlassUI: reglas de implementación

La guía `docs/UIGLASS_VISUAL_GUIDE_V1.md` es la fuente de verdad. No crear un segundo lenguaje visual.

- Escritorio: reutilizar componentes Glass aprobados y reemplazar estilos locales solo tras comparación visual y pruebas.
- Móvil: portar tokens y patrones de superficie, borde, reflexión, radios, tipografía y estados; adaptar blur y animaciones al rendimiento móvil.
- Mantener blanco dominante, identidad lila/púrpura, translucidez, bordes finos y reflejo superior.
- Respetar navegación oficial y diseño especial de Emme.
- Mantener animaciones contenidas y tiempos definidos en la guía.
- Respetar accesibilidad: contraste, tamaño táctil, escalado de texto y alternativa a movimiento reducido.

## 7. Seguridad y datos

Antes de exponer la API en red:
- autenticación y autorización por endpoint/acción;
- expiración, revocación y rotación de credenciales;
- secretos fuera del repositorio y almacenamiento seguro;
- limitación de intentos y protección de abuso;
- validación de entradas y límites de tamaño;
- no exponer IMEI, notas de contraseña, tokens públicos ni datos financieros innecesarios;
- HTTPS/TLS para redes no confiables; no publicar el servidor LAN directamente a internet;
- auditoría de acciones sensibles;
- pruebas de aislamiento entre usuarios y roles.

## 8. Migraciones

Los prefijos repetidos 039 y 043 no deben resolverse renumerando archivos históricos sin analizar bases existentes. Diseñar un identificador de migración inequívoco, mantener compatibilidad con versiones ya aplicadas y probar:
1. instalación limpia desde cero;
2. actualización desde una base de versión anterior;
3. actualización desde bases que ya aplicaron cualquiera de las variantes duplicadas;
4. repetición segura del arranque;
5. rollback o recuperación documentada.

## 9. Secuencia de cierre recomendada

**P0 - Seguridad de liberación**
- Confirmar CI Python y Flutter.
- Probar instalación limpia y actualización de base.
- Revisar permisos, transacciones, doble envío y aislamiento.
- No publicar sincronización ni Emme como terminados mientras no existan pruebas.

**P1 - Dominio de escritorio**
- Cerrar venta, devolución, inventario, finanzas, caja y reparación con pruebas de integración.
- Corregir inconsistencias de transacción/idempotencia.
- Validar tickets, auditoría y reportes contra los movimientos persistidos.

**P2 - API y móvil**
- Contratos y permisos específicos.
- Pruebas API automatizadas.
- Implementar registro de dispositivo y sync real.
- Refactor Flutter por capas y pruebas de widgets/repositorios.

**P3 - UIGlass**
- Auditoría pantalla por pantalla de escritorio.
- Design system Flutter y equivalencia visual móvil.
- Pruebas de resolución, accesibilidad y rendimiento.

**P4 - Emme**
- Registro tipado de comandos.
- Adaptadores STT/TTS.
- Modo consulta y navegación.
- Confirmaciones, permisos y auditoría.
- Pruebas de voz con ruido, errores de reconocimiento y cancelación.

**P5 - Beta**
- Prueba con base de datos clonada.
- Prueba de escritorio y Android en la misma LAN.
- Desconexión/reconexión y conflicto de datos.
- Matriz de roles.
- Backup/restauración.
- UAT con operaciones reales controladas.
- Etiquetar versión beta solo con CI verde y acta de pruebas.

## 10. Criterio de “100% funcional”

No significa que existan pantallas o endpoints. Significa que cada flujo crítico tiene:
- ruta de acceso desde la interfaz;
- permiso correcto;
- validación de negocio;
- persistencia transaccional;
- efectos secundarios consistentes;
- auditoría;
- tratamiento de errores;
- pruebas automatizadas;
- prueba de extremo a extremo en escritorio y móvil cuando aplique.

Hasta cumplirlo, el estado correcto es **auditoría completada, implementación y certificación pendientes por fases**.

## 11. Protección del checkpoint

No modificar ni fusionar:
`checkpoint/comunicacion-movil-escritorio-2026-10-27`

Toda implementación debe permanecer en:
`audit/arquitectura-emme-glassui-2026-10-30`

El checkpoint de referencia sigue siendo:
`b372e9ca9a23223aac453d2ed1ced7bf5d9650d5`


## 12. Resultado de CI observado después del cierre

- **Python:** ejecución `41159137566`, conclusión `success`, commit `d83c9a476db878f29f24b999aadfa98c82787ca0`.
- **Flutter analyze + APK debug:** ejecución `41158937579`, conclusión `success`, commit `b9b5c116f4e0fab7ceb520f579100415d060382d`.
- Artefacto APK: `eshokfix-mobile-debug-apk`, tamaño 77,442,545 bytes, SHA-256 `b1a8ac6f92d6455d5ac086b10458c737fdd3f69203e347d0a181575707fa2ac4`, caduca el 2026-11-14.
- Las ejecuciones Python anteriores fueron canceladas por concurrencia y fueron sustituidas por la ejecución exitosa indicada arriba.

**Alcance de esta evidencia:** CI verde confirma que la suite Python existente pasó y que Flutter analizó y compiló el APK debug en GitHub Actions. No demuestra que todos los módulos estén integrados ni que la app haya pasado pruebas físicas de uso, sincronización real, voz, caja, impresoras, cámara o escenarios de red. El APK es un artefacto de compilación de la rama de auditoría, no debe etiquetarse como beta final.


## Actualización de implementación incremental

**Última revisión:** 2026-10-31

Cambios añadidos después del cierre documental inicial:

- app/services/normal_return_service.py: la finalización de devoluciones utiliza SAVEPOINT y revierte los efectos parciales cuando falla el cierre financiero, también con conexión suministrada por el llamador.
- tests/test_normal_return_service.py: prueba de regresión que fuerza un fallo al cerrar la devolución y verifica que no queden operaciones, devoluciones, movimientos de caja o inventario parciales.
- app/services/emme_service.py: primera capa de comandos permitidos de Emme. Incluye ayuda y búsqueda de expedientes, devuelve un resumen acotado y comprueba permisos. No ejecuta SQL libre, comandos del sistema ni mutaciones.
- tests/test_emme_service.py: pruebas para permisos, búsqueda, minimización de datos y rechazo de instrucciones no reconocidas.
- mobile/lib/theme/glass_theme.dart: tokens y tema UIGlass ligero para Flutter, sin blur costoso, con superficies blancas, lila/púrpura, bordes finos y navegación coherente.
- mobile/lib/main.dart: adopta el tema compartido móvil.
- mobile/test/theme/glass_theme_test.dart: pruebas de tema y renderizado.
- .github/workflows/mobile.yml: incorpora flutter test al flujo de CI.
- app/api/mobile_api.py: serializa en proceso las acciones móviles que usan clave de idempotencia para evitar que peticiones simultáneas de una misma instancia atraviesen a la vez la ventana de lectura-cache/mutación/guardado.

### Límites que siguen abiertos

- El bloqueo de idempotencia actual protege concurrencia dentro de un único proceso API. Una instalación multi-worker necesita una reserva transaccional en base de datos y una recuperación explícita de solicitudes interrumpidas antes de declararse segura para ese despliegue.
- Emme tiene un motor de comandos seguro, pero todavía no está conectado al núcleo animado de la cabecera, captura de voz, reconocimiento de voz ni síntesis de voz. No se declara como asistente de voz terminado.
- UIGlass móvil ya tiene tokens y tema global, pero faltan revisar y migrar las superficies particulares de todas las pantallas y compararlas con los componentes desktop congelados.
- La sincronización móvil soporta acciones concretas de diagnóstico y transición de expedientes por endpoints específicos. El endpoint genérico de push sigue rechazando entidades no implementadas. No hay sincronización universal de clientes, equipos, inventario, ventas, caja, garantías y configuración.
- La validación física de impresoras, cámara, micrófono, permisos Android, descubrimiento LAN y escenarios de recuperación offline requiere ejecución en equipos reales.

Los workflows de CI disparados por estos commits deben estar en estado success sobre el HEAD actual antes de congelar la beta. Una compilación o análisis aislado no sustituye la prueba funcional completa.
