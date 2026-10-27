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

## Estado actual

- API de lectura autenticada y descubrimiento en LAN existentes.
- Cola SQLite móvil y primitivas de protocolo en servidor existentes.
- Aún no existe sincronización bidireccional de mutaciones de negocio.
- El endpoint de descarga de evidencia está disponible en la API; la interfaz móvil para descargar/mostrar archivos sigue pendiente.
- La opción remota no se debe considerar lista hasta probarla en redes distintas y verificar las condiciones de cualquier relay/VPN usado.