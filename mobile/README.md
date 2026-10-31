# eShokFix Mobile

Aplicación Flutter para consultar órdenes de reparación de eShokFix, conectada a la API local del taller.

## Funciones disponibles

- Inicio de sesión con token guardado de forma segura.
- Descubrimiento automático de la PC por UDP en la red local.
- Consulta y búsqueda de expedientes, detalle y evidencias.
- Caché local SQLite para lectura sin conexión.
- Edición de diagnóstico y acciones de estado autorizadas.
- Cola local para reintentar cambios móviles pendientes.
- Configuración del icono Android desde el logotipo oficial `app/assets/eShokFixLogo.png`.

## API de Windows independiente del escritorio

La API se ejecuta como proceso separado de la ventana de eShokFix. La tarea programada de Windows la inicia al arrancar el equipo, aplica las migraciones pendientes antes de abrir la base de datos y activa el descubrimiento UDP solo después de que la API HTTP esté escuchando.

Puertos de la red local:

- TCP `8765`: API HTTP.
- UDP `45876`: descubrimiento de la PC.
- La IP se detecta desde la interfaz de red real. No codifiques una IPv4 fija en la app.

### Instalar el arranque automático

Desde CMD, en la raíz del repositorio:

```cmd
scripts\\install_mobile_api_startup.cmd
```

Ejecuta CMD como Administrador. La tarea usa `C:\\eShokFix\\.venv\\Scripts\\python.exe` relativa a la carpeta del repositorio, por lo que conserva la ruta donde esté instalado el proyecto. La tarea corre como SYSTEM y escribe su registro en `data\\mobile_api.log`.

Para iniciarla ahora, sin reiniciar Windows:

```cmd
schtasks /Run /TN "eShokFix Mobile API"
```

Para verificar los puertos:

```cmd
netstat -ano | findstr ":8765"
netstat -ano -p udp | findstr ":45876"
```

Prueba la API desde la PC con `http://192.168.0.19:8765/health` solo si esa sigue siendo la IPv4 actual. Si cambia, consulta `ipconfig` y usa la IPv4 de Ethernet que esté activa. En el teléfono no uses `127.0.0.1`.

Para quitar el arranque automático, ejecuta desde CMD como Administrador:

```cmd
scripts\\uninstall_mobile_api_startup.cmd
```

El registro de errores está en `data\\mobile_api.log`. No expongas TCP 8765 a Internet; limita el acceso a una red privada de confianza.

## Preparar y compilar la app Android

Desde CMD, entra a la carpeta móvil:

```cmd
cd mobile
flutter pub get
dart run flutter_launcher_icons
flutter analyze
flutter test
flutter build apk --debug
```

Instala el APK de prueba con:

```cmd
flutter install
```

Si el proyecto Android local aún no tiene sus archivos de plataforma, genera Android una sola vez con `flutter create --platforms android .` desde `mobile`. Después vuelve a ejecutar `flutter pub get` y `dart run flutter_launcher_icons`.

## Alcance de sincronización

La API ya permite consultar expedientes y realizar acciones autorizadas. La infraestructura de cola offline y el contrato de sincronización existen, pero la sincronización general de todos los tipos de movimiento del taller (incluidos cobros) y los avisos inteligentes del escritorio requieren conectar cada entidad a sus servicios de negocio y a las notificaciones. No debe considerarse completada por el simple hecho de mantener la API encendida.

## Seguridad

La API local usa HTTP en una red de confianza y requiere autenticación para las rutas de negocio. No crees reglas de reenvío de puertos desde el router a Internet. Para acceso remoto, usa una VPN privada y valida el despliegue antes de producción.
