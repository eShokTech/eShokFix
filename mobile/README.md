# eShokFix Mobile

Aplicación Flutter para consultar órdenes de servicio desde el teléfono y realizar cambios autorizados de diagnóstico y estado contra la API de eShokFix Desktop.

## Funciones implementadas

- Inicio de sesión y almacenamiento seguro del token.
- Búsqueda y consulta de órdenes y detalle técnico.
- Caché SQLite de órdenes consultadas para lectura sin conexión.
- Edición de diagnóstico con validación del servidor.
- Acciones de estado disponibles según permisos y reglas de negocio.
- Cola SQLite persistente para cambios de diagnóstico y acciones que fallan por problemas de transporte.
- Reintento manual desde la pestaña Cuenta y reintento al regresar la app a primer plano.
- Descubrimiento de la PC por UDP dentro de la misma LAN.

La cola local conserva los cambios hasta que el servidor confirma su aplicación. Los rechazos de autenticación, permisos o reglas de negocio no se consideran sincronizados. Como la conexión puede perderse después de que el servidor haya aplicado una acción, la idempotencia de las acciones en cola debe verificarse antes de usarla como garantía de ejecución exactamente una vez.

## Requisitos

- Flutter estable y Android SDK para compilar Android.
- eShokFix Desktop con migraciones aplicadas y API móvil disponible.
- Para la primera conexión, PC y teléfono en una red privada compatible.
- Para acceso remoto, una VPN privada configurada en ambos dispositivos; no exponer el puerto de la API directamente a Internet.

## Preparar y comprobar Android

Desde esta carpeta, genera los archivos de plataforma si el proyecto aún no los tiene:

```powershell
flutter create --platforms android .
flutter pub get
flutter analyze
flutter test
flutter run
```

Si ya existen los archivos Android, no es necesario volver a ejecutar flutter create.

Para desarrollo en una red local con HTTP, revisa android/app/src/main/AndroidManifest.xml y habilita tráfico sin cifrar únicamente en el entorno de pruebas. Antes de producción, configura HTTPS y elimina el permiso HTTP.

## Conectar con la PC del taller

En la versión de desarrollo, eShokFix Desktop inicia la API móvil después de aplicar las migraciones. Para diagnóstico manual desde la raíz del repositorio:

```powershell
$env:MOBILE_API_HOST = "0.0.0.0"
$env:MOBILE_API_PORT = "8765"
python -m app.api.run_mobile_api
```

Usa el entorno virtual del proyecto si existe. Permite TCP 8765 y UDP 45876 únicamente en la red privada de confianza. UDP 45876 solo sirve para descubrir la PC en la LAN; las órdenes siguen requiriendo autenticación.

Obtén la IPv4 de la PC con ipconfig. En el inicio de sesión móvil, pulsa **Buscar PC en mi red**. Si no aparece, introduce manualmente http://IP-DE-LA-PC:8765, por ejemplo http://192.168.1.20:8765.

No uses 127.0.0.1 en el teléfono: esa dirección apunta al propio teléfono. Para el emulador Android suele utilizarse http://10.0.2.2:8765.

## API utilizada

- POST /v1/auth/login
- GET /v1/auth/me
- GET /v1/orders?q=&page=1&page_size=20
- GET /v1/orders/{id}
- GET /v1/orders/{id}/evidence
- PATCH /v1/orders/{id}/diagnosis
- POST /v1/orders/{id}/actions

La API no devuelve en el contrato inicial el IMEI, la nota de contraseña del equipo ni los importes financieros. La pantalla de evidencia muestra metadatos; captura y sincronización de archivos adjuntos siguen pendientes.

## Alcance remoto y limitaciones

La URL base se puede configurar en la app, pero eso por sí solo no crea conectividad desde otra red. Para acceso remoto, conecta el PC y el teléfono a la misma VPN privada y usa la IP privada de VPN del PC. No crees una redirección pública para TCP 8765. El plan de VPN debe permitir el uso comercial del taller y la conexión real debe probarse desde datos móviles antes de considerarla lista.
