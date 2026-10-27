# eShokFix: sincronización remota con presupuesto cero

## Objetivo

Permitir que la app móvil consulte y, cuando las operaciones estén implementadas y autorizadas, sincronice cambios aunque el teléfono use otra Wi-Fi o datos móviles. El costo recurrente obligatorio debe ser $0 MXN.

## Arquitectura por etapas

1. **Offline-first local**: SQLite en el teléfono conserva órdenes cacheadas y una cola durable de cambios con identificador único de evento. Los cambios no se borran hasta recibir confirmación del servidor.
2. **Sincronización segura en la LAN**: API FastAPI existente, autenticación y permisos por operación. El descubrimiento UDP es solo para la misma red y nunca será un mecanismo remoto.
3. **Transporte remoto intercambiable**: mantener la lógica de sincronización independiente del transporte. Preferir una VPN privada gratuita solo si su licencia/plan permite el uso comercial real del taller. Alternativa autogestionada: WireGuard, pero requiere una ruta entrante alcanzable, IP pública o un nodo puente; CGNAT puede impedirlo.
4. **Si no hay ruta directa**: un relay/túnel necesita un equipo o proveedor alcanzable desde ambos extremos. No prometer $0 hasta verificar límites, condiciones comerciales, disponibilidad y necesidad de dominio/servidor.
5. **Conflictos y seguridad**: cada evento debe validar esquema, permisos, propietario y estado de la orden en el servicio de dominio. Usar idempotencia, auditoría, límites de tamaño y TLS. Nunca aceptar SQL ni nombres de funciones enviados por el cliente.
6. **Disponibilidad**: si el PC está apagado, el móvil conserva datos y cambios pendientes. La sincronización se reanuda cuando el PC vuelve a estar disponible. El PC debe estar encendido y con Internet para reflejar cambios en la base principal.

## Decisión de costo cero

No abrir el puerto de la API al Internet público ni guardar credenciales en la cola de cambios. Probar primero con la conexión privada gratuita que se autorice para el uso comercial. Si no existe una opción gratuita apropiada, evaluar autohospedaje antes de asumir costos. No se necesita una base de datos en la nube para la primera fase.

## Criterios de aceptación

- La app muestra órdenes previamente sincronizadas sin conexión.
- Los cambios pendientes sobreviven al cierre y reinicio de la app.
- Reintentar el mismo evento no duplica una operación.
- Permisos revocados o sesión vencida bloquean sincronización remota.
- Cambio de Wi-Fi a datos móviles recupera la conexión sin perder la cola.
- PC apagado no causa pérdida de cambios locales.
- La prueba de conexión remota no requiere exponer directamente el puerto TCP 8765.

## Estado de implementación actualizado

- La app puede consultar órdenes y expedientes con autenticación, y mantener una caché SQLite de lectura.
- Se añadieron endpoints autenticados para guardar diagnóstico mediante `save_service_diagnosis` y aplicar acciones de estado mediante `apply_service_order_action`. Ambos respetan permisos y reglas del dominio.
- La pantalla de detalle permite editar diagnóstico y ejecutar acciones de estado válidas.
- La cola SQLite admite cambios de diagnóstico y acciones de estado cuando la petición falla por un problema de transporte. En la pestaña Cuenta existe un botón para reintentar cambios pendientes.
- La cola se procesa en orden de creación y conserva los fallos para reintento. Un rechazo de permisos o de regla de negocio no se presenta como éxito.
- Pendiente: actualizar automáticamente al recuperar red, mostrar estado/contador de pendientes, conflictos y versiones de registros, adjuntar evidencia desde móvil, y completar las demás operaciones de negocio.
- Pendiente de validación: ejecución real de Flutter analyze y pytest sobre el commit final, y pruebas de conexión con teléfono y PC reales.

## Conectar desde otra red sin publicar el puerto

La app ya permite escribir una URL base. Por eso, cuando el PC y el móvil compartan una VPN privada, se puede configurar en la app la dirección VPN del PC con el puerto de la API, por ejemplo `http://100.x.y.z:8765` si la VPN asigna una IP privada de ese rango. Es solo un ejemplo, no una dirección garantizada.

1. Instala y configura la misma VPN privada en el PC del taller y en el móvil.
2. Comprueba que el plan y las condiciones permitan el uso comercial del taller; no des por hecho que todo plan gratuito lo permite.
3. Verifica que eShokFix de escritorio mantenga activa la API móvil y que el firewall permita el tráfico únicamente desde la interfaz/red privada confiable.
4. En la app, escribe la IP privada de la VPN del PC y el puerto configurado, y luego inicia sesión con la cuenta de eShokFix.
5. Prueba lectura y una actualización de diagnóstico. No hagas redirección de puertos del router hacia TCP 8765.

La VPN solo resuelve el camino de red. No sustituye HTTPS en redes no confiables, permisos ni pruebas de seguridad. No considerar completada esta etapa hasta probar Wi-Fi doméstica, datos móviles, cambio de red, PC apagado y reconexión.