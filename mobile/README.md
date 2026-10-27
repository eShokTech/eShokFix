# eShokFix Mobile

Primera versión de la aplicación móvil Flutter. Incluye inicio de sesión contra la API de eShokFix, panel de resumen, búsqueda de órdenes, detalle técnico y listado de evidencias. Esta versión es de consulta; todavía no captura fotos ni modifica expedientes.

## Requisitos

- Flutter estable y Android Studio para generar y compilar Android.
- eShokFix de escritorio con las migraciones aplicadas.
- Teléfono y PC conectados a la misma red Wi-Fi para pruebas locales.

## Preparar la plataforma Android

Desde esta carpeta, genera los archivos de plataforma:

```powershell
flutter create --platforms android,ios .
flutter pub get
flutter analyze
flutter run
```

Si solo se compilará Android, se puede usar `flutter create --platforms android .`.

Para desarrollo en una red local con HTTP, abre `android/app/src/main/AndroidManifest.xml` y añade `android:usesCleartextTraffic="true"` al elemento application. Esto es solo para pruebas en una red de confianza. Antes de producción se debe configurar HTTPS y retirar el permiso de tráfico HTTP sin cifrar.

## Conectar con el servidor del taller

En la versión de desarrollo, eShokFix Desktop inicia la API móvil automáticamente después de aplicar las migraciones. Si necesitas iniciarla manualmente para diagnosticarla, abre CMD o PowerShell en la carpeta raíz del repositorio:

```powershell
$env:MOBILE_API_HOST = "0.0.0.0"
$env:MOBILE_API_PORT = "8765"
python -m app.api.run_mobile_api
```

Activa primero el entorno virtual de eShokFix si usas uno. Permite el puerto TCP 8765 y UDP 45876 en el firewall solo para la red privada de confianza. UDP 45876 se utiliza únicamente para descubrir la dirección de la PC; el acceso a órdenes sigue requiriendo autenticación.

Obtén la IPv4 de la PC con `ipconfig`. En la pantalla de inicio de sesión, pulsa **Buscar PC en mi red**. La app envía una búsqueda UDP local y, si encuentra eShokFix, completa la dirección automáticamente. Después inicia sesión con tu usuario y contraseña. Si la búsqueda no encuentra el equipo, puedes introducir manualmente `http://IP-DE-LA-PC:8765`, por ejemplo `http://192.168.1.20:8765`.

No uses `127.0.0.1` en el teléfono: esa dirección apunta al propio teléfono, no a la PC. Para el emulador Android suele utilizarse `http://10.0.2.2:8765`.

## Endpoints usados

- `POST /v1/auth/login`
- `GET /v1/auth/me`
- `GET /v1/orders?q=&page=1&page_size=20`
- `GET /v1/orders/{id}`
- `GET /v1/orders/{id}/evidence`

La app guarda el token con almacenamiento seguro del dispositivo. La API no devuelve en esta primera versión el IMEI, la nota de contraseña del equipo ni los importes financieros. La evidencia muestra metadatos, no descarga el archivo todavía.
