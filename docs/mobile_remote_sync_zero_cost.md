# eShokFix: sincronización remota con presupuesto cero

## Objetivo

Permitir que la app móvil consulte y sincronice cambios con la base principal del PC, incluso si el teléfono usa otra Wi-Fi o datos móviles. El costo recurrente obligatorio debe ser $0 MXN, sin sacrificar seguridad.

## Arquitectura

1. **Offline-first local:** SQLite conserva órdenes consultadas y una cola durable de cambios con identificador único. Los cambios no se borran hasta recibir confirmación del servidor.
2. **API local autenticada:** la API FastAPI existente aplica autenticación, permisos y reglas de dominio.
3. **Transporte remoto:** usar una VPN privada entre el teléfono y el PC. La licencia/plan debe permitir el uso comercial real del taller. WireGuard autogestionado puede ser gratuito, pero necesita una ruta entrante alcanzable o un nodo puente; CGNAT puede impedir la conexión directa.
4. **Sin exposición pública:** no redirigir el puerto TCP 8765 del router hacia Internet. Una VPN solo resuelve el transporte y no sustituye HTTPS cuando corresponda.
5. **Integridad:** los eventos deben validar esquema, permisos y estado del expediente. Las acciones que cambian estados requieren idempotencia real para evitar duplicados si se pierde una respuesta después de aplicar el cambio.
6. **Disponibilidad:** si el PC está apagado, el teléfono conserva la cola local. La base principal solo recibe los cambios cuando el PC vuelve a estar disponible y la conexión se recupera.

## Estado comprobado en el repositorio

- La app consulta órdenes autenticadas y conserva una caché SQLite para lectura sin conexión.
- Se añadieron endpoints autenticados para actualizar el diagnóstico y ejecutar acciones de estado a través de servicios de dominio existentes.
- La pantalla de detalle permite editar diagnóstico y ejecutar acciones de estado autorizadas.
- La cola local conserva mutaciones de diagnóstico y estado cuando fallan por problemas de transporte.
- Existe reintento manual y un intento de sincronización al volver la app a primer plano.
- El último commit consultado tiene los flujos de GitHub Actions Tests y Mobile Flutter completados con conclusión success.

## Pendiente antes de declarar el sistema terminado

- Implementar y probar idempotencia del lado del servidor para acciones en cola; no asumir que un reintento es exactamente una vez.
- Mostrar contador y estado claro de cambios pendientes, conflictos y errores recuperables.
- Completar captura y carga de evidencia desde el teléfono.
- Cubrir el resto de las operaciones de negocio que realmente deban estar disponibles en móvil.
- Probar con un PC y teléfono reales: misma Wi-Fi, cambio de Wi-Fi a datos, PC apagado y reconexión.
- Confirmar que el plan de VPN elegido permita uso comercial y funcione sin costo recurrente en la red concreta del taller.
- Verificar TLS/HTTPS y reglas del firewall para la configuración de producción.

## Prueba remota segura

Cuando el PC y el teléfono estén unidos a la misma VPN privada, configura en la app la dirección VPN del PC y el puerto de API, por ejemplo http://100.x.y.z:8765 si esa es la IP privada asignada. Es solo un ejemplo, no una dirección garantizada. Confirma que la API de escritorio esté activa y que el firewall acepte tráfico únicamente por la interfaz/red privada de confianza.

No marcar la fase remota como completada hasta probar desde datos móviles, verificar lectura y una actualización de diagnóstico, y confirmar que TCP 8765 no está publicado directamente en Internet.
