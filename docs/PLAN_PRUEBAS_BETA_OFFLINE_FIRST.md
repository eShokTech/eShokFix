# Fase de pruebas beta: autonomía offline y sincronización

## Objetivo de aceptación

eShokFix Desktop y eShokFix Mobile deben operar de forma autónoma. Cada instalación conserva sus propios datos y cambios cuando no existe conectividad. Al recuperar una ruta de red, las instalaciones intercambian cambios sin duplicarlos ni perderlos.

## Reglas no negociables

1. La base de datos local de cada instalación es suficiente para continuar las operaciones que esa plataforma soporta.
2. La red LAN debe preferir comunicación directa PC ↔ Android, sin depender de Internet.
3. Si los equipos están en redes diferentes, deben usar un transporte remoto seguro hacia un servicio de sincronización controlado por eShokTech.
4. No se expone directamente a Internet la API HTTP local del taller.
5. Cada instalación tiene un ID persistente; cada evento tiene un UUID global.
6. Outbox y modificación local se escriben en una misma transacción.
7. Inbox aplica idempotencia persistente. Repetir el mismo evento no vuelve a ejecutar efectos.
8. Los eventos se confirman únicamente después de aplicar correctamente la operación de dominio.
9. Los conflictos se resuelven por entidad y reglas de negocio, nunca con una política universal de “última escritura gana”.
10. El estado de cada cambio debe ser visible: pendiente, sincronizado, conflicto o error recuperable.

## Topología prevista

- **Modo LAN:** descubrimiento UDP en la red local y API de sincronización autenticada sobre la IP privada del PC.
- **Modo remoto:** VPN privada/autogestionada o relay propio. La API de negocio no se publica directamente.
- **Modo aislado:** Desktop y Mobile trabajan contra sus bases locales y retienen los eventos en outbox.
- **Reencuentro:** cada par de instalaciones intercambia eventos pendientes y deltas desde un cursor durable.

## Estado de implementación (2026-10-31)

- F0 iniciado en la app Android: perfil de sesión verificada almacenado en Android Secure Storage y restauración offline limitada a 30 días desde la última validación online.
- Un rechazo explícito 401/403 del servidor invalida la sesión local y no habilita el modo offline.
- El modo offline se identifica visualmente al abrir la aplicación sin acceso al servidor.
- F0 todavía requiere prueba física en Android; F1 y las fases posteriores permanecen pendientes.

## Orden de implementación

### F0. Acceso local sin servidor
- Persistir perfil de la última sesión validada.
- Permitir reabrir la sesión sin conexión durante una ventana limitada.
- No habilitar offline si el servidor rechaza explícitamente la sesión por 401/403.
- Mostrar un estado visible de modo offline.

### F1. Escrituras locales reales
- Guardar la mutación de negocio y su evento outbox en una sola transacción SQLite.
- Actualizar la vista local inmediatamente.
- Mantener un historial de cambios y estado de sincronización.
- No declarar sincronizadas operaciones solo por haber sido encoladas.

### F2. Protocolo y registro de instalaciones
- ID estable y revocable por instalación.
- Autenticación de dispositivo.
- Inbox/outbox durable y deduplicación.
- Cursor incremental por instalación.
- Push/pull por lotes, límites, backoff y reanudación.

### F3. Reglas de conflicto
- Diagnóstico/notas: historial de revisiones y resolución explícita si hay ediciones concurrentes.
- Estados de órdenes: validar transición contra el estado vigente en servidor; rechazar transiciones incompatibles sin perder el borrador local.
- Inventario: libro de movimientos, no sobrescritura de cantidades.
- Ventas/pagos/caja: eventos financieros inmutables, conciliación y reversos; no aplicar un “último cambio gana”.
- Clientes/dispositivos: identidad estable y detección de colisiones antes de fusionar.

### F4. Transporte
- LAN directa como primera opción.
- Transporte remoto privado para redes distintas.
- Comprobar CGNAT y disponibilidad de conectividad entrante antes de elegir el despliegue autohospedado.
- Cifrado, rotación/revocación de credenciales y auditoría.

## Pruebas de aceptación con Windows + Android

1. Iniciar sesión online en ambos.
2. Abrir una orden en Android y comprobar su caché local.
3. Desactivar Wi-Fi y datos móviles del teléfono.
4. Cerrar y volver a abrir la app. Debe restaurar la sesión offline.
5. Modificar un dato local permitido. Debe verse inmediatamente y quedar pendiente.
6. Mantener la PC desconectada o trabajar en ella de forma independiente.
7. Reconectar ambos a la misma LAN. Debe sincronizar por ruta local.
8. Repetir el mismo envío varias veces. No debe duplicar registros ni efectos.
9. Repetir con Android en datos móviles y PC en otra red, usando el transporte remoto seguro.
10. Apagar la PC mientras Android tiene pendientes. No se deben perder los cambios.

## Límites de seguridad para la primera beta

- El acceso offline se concede solo después de una autenticación online previa y por una ventana limitada.
- Un primer inicio de sesión no puede validarse sin conexión.
- Las acciones críticas de caja, pagos, ventas y stock no se habilitan offline hasta que su modelo de conciliación haya sido implementado y probado.
- La cola local no es prueba de sincronización: un evento solo cambia a sincronizado después de una confirmación verificable del receptor.
- Las pruebas iniciales deben usar una copia de la base de datos, nunca la base de producción del taller.
