# eShokFix Mobile: sesión, operaciones protegidas y acceso biométrico

## Sesión

- El token de acceso permanece únicamente en memoria.
- Cada arranque en frío empieza en LoginScreen; no se restaura la sesión autenticada.
- Se guarda una sugerencia del último usuario (ID, nombre y rol) por instalación para prellenar el nombre de usuario.
- El cierre manual de sesión elimina los datos de sesión, pero conserva la sugerencia del último usuario.
- Los estados `inactive` y `paused` de Android no destruyen por sí mismos la sesión. Esto es necesario para regresar de cámara, selector de archivos, WhatsApp y otras actividades externas.
- Si Android termina el proceso, la siguiente instancia vuelve a LoginScreen porque la autenticación nunca se persistió.

## Operaciones protegidas

`MobileOperationGuard` proporciona un registro anidado y seguro ante excepciones. Una operación se marca al iniciar y se libera en un bloque `finally`. El cierre manual de sesión se rechaza mientras existan operaciones registradas.

Los módulos futuros deben ejecutar sus operaciones sensibles dentro de `api.operations.run(label, action)`. Etiquetas previstas: cámara, selección de evidencia, exportación, compartir por WhatsApp, impresión de ticket, impresión de garantía y actualización.

La rama móvil actual sólo tiene sincronización de cambios y consulta de evidencias. No contiene todavía captura de cámara, exportación de evidencias, impresión ni redirección WhatsApp. No se simula integración donde el flujo aún no existe.

## Huella del administrador

La huella rápida no se habilita automáticamente en esta entrega. La API actual no distingue a un propietario de un usuario con rol ADMIN ni devuelve una autorización de propietario para registrar el acceso biométrico.

El paquete local_auth sólo confirma que el sistema operativo aceptó alguna biometría inscrita en el dispositivo. No identifica qué dedo se utilizó ni qué persona física lo puso. Por tanto, habilitarlo únicamente porque el último usuario tiene rol ADMIN permitiría que otra persona con una huella añadida al mismo teléfono pudiera entrar como administrador.

Para habilitarlo de forma segura se necesita una autorización de propietario independiente del rol ADMIN, vinculada a la instalación y al ID exacto del administrador, además de una vinculación criptográfica invalidable cuando cambie el conjunto de biometrías inscritas. Después se puede mostrar la huella automáticamente sólo cuando el último usuario recordado sea ese administrador; Cancelar debe devolver al selector/entrada normal de usuario.
