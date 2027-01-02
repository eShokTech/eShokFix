# eShokFix Desktop

Aplicación de escritorio para Windows (primera plataforma), parte del ecosistema eShokFix junto con eShokFix Mobile y eShok App Manager.

## Objetivo

Reconstruir la aplicación de PC sobre una base mantenible, tomando eShokFix Mobile como referencia funcional. La aplicación de escritorio debe cubrir el flujo completo del taller y compartir los datos con Mobile sin exigir que el usuario esté junto a la PC.

## Arquitectura

- **Desktop:** Python + PySide6, SQLite local y una interfaz optimizada para teclado, mouse y pantallas grandes.
- **Mobile:** Flutter. El repositorio móvil se conserva como referencia y cliente móvil independiente.
- **Licencias:** producto `eshokfix`, emitidas y administradas por eShok App Manager. La app de PC debe verificar la firma Ed25519 con la misma clave pública fijada por Mobile; nunca confiar en una clave recibida sin validarla.
- **Sincronización:** motor offline-first con outbox/inbox, identificadores UUID, versiones por registro, tombstones para eliminaciones, idempotencia y resolución explícita de conflictos.
- **Transporte:** API HTTPS autenticada. No exponer SQLite ni puertos de escritorio a Internet. La sincronización debe pasar por un servicio/API autorizado del ecosistema eShok.
- **Compatibilidad:** mantener los contratos de datos compartidos con Mobile; las migraciones deben ser versionadas y no destructivas.

## Módulos funcionales

1. Panel e indicadores del taller.
2. Clientes y dispositivos.
3. Proveedores y catálogo de artículos, costos y existencias informadas por proveedor.
4. Órdenes de servicio, diagnóstico, estados, historial y evidencias.
5. Cotizaciones, mano de obra, refacciones, anticipos y pagos.
6. Inventario, movimientos y alertas de existencias.
7. Punto de venta, ventas y precios de mayoreo.
8. Caja, movimientos, cortes y conciliación.
9. Garantías.
10. Reportes.
11. Usuarios, roles, permisos y auditoría.
12. Configuración del establecimiento, impresión y respaldos.
13. Estado de licencia, dispositivos vinculados y sincronización.

## Reglas de sincronización

- Cada instalación conserva una base local para operar temporalmente sin Internet.
- Los cambios se registran en una cola transaccional local antes de intentar sincronizar.
- El servidor asigna/valida el ámbito de empresa; nunca se acepta un `company_id` arbitrario como autorización.
- Los eventos se envían con UUID e idempotency key; reintentar no duplica órdenes, pagos ni ventas.
- Los conflictos de edición no se resuelven silenciosamente con "última escritura gana" para pagos, caja, ventas o movimientos de inventario.
- Las operaciones financieras y de inventario se modelan como eventos inmutables y auditables.
- Las fotos/evidencias se sincronizan como archivos con hash y metadatos, no como blobs gigantes dentro de cada evento.
- La interfaz muestra último contacto, pendientes, errores y conflictos de sincronización.

## Seguridad

- HTTPS obligatorio para endpoints remotos.
- Tokens y secretos en el almacén seguro del sistema operativo.
- Verificación de firmas de licencia Ed25519 y vinculación a instalación.
- No guardar claves de licencia en texto plano ni registrar tokens en logs.
- Validación de permisos tanto en cliente como en servidor.
- No incluir credenciales, claves privadas ni secretos en el repositorio.

## Desarrollo

Requisitos: Python 3.12+ y Windows 10/11. La estructura inicial de escritorio vive en `src/eshokfix_pc`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m eshokfix_pc
```

## Estado

Esta rama inicia la reconstrucción. No se debe considerar lista para producción hasta completar integración real con App Manager, sincronización servidor-móvil, migraciones, pruebas, empaquetado y validación de seguridad.

## Experiencia Windows (Bloque A)

La edición Desktop adapta los flujos de eShokFix Mobile a teclado, mouse y ventanas de Windows:
- Órdenes de servicio, expediente, estados, pagos, refacciones, garantías y evidencias desde archivos locales.
- Clientes, equipos, proveedores, inventario, compras, ventas, caja, reportes, usuarios y configuración.
- Punto de venta con carrito de varios productos, precio público y mayoreo.
- Lectores USB de códigos de barras tipo teclado: enfoca el campo de búsqueda y escanea; no se utiliza cámara para QR.
- Impresión con el subsistema nativo de Windows y el selector de impresoras instaladas. Desktop no depende de Printer Bridge.
- En PC se administran las órdenes y se imprime el ticket normal. Los avisos al cliente por WhatsApp y el flujo de entrega/aviso son exclusivos de eShokFix Mobile y no forman parte de Desktop.
- Inicio de sesión local con contraseña derivada mediante PBKDF2, bloqueo por intentos fallidos y sesión protegida en el almacén seguro de Windows.
- Datos locales y cola de sincronización preparados para la siguiente etapa de integración bidireccional con Mobile.

La paridad funcional se valida módulo por módulo. No se considera completa una función que solo tenga una pantalla o un botón sin operación real.
