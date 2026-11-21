# API local de impresión eShokFix

## Objetivo

Permitir que eShokFix Mobile solicite tickets al PC Windows de la sucursal cuando el teléfono no tenga una impresora Bluetooth. La PC permanece encendida, recibe el trabajo por la API local y lo envía a una impresora instalada en Windows mediante el spooler del sistema.

## Arquitectura

1. Desktop inicia el servicio FastAPI local junto con la ventana principal.
2. El servicio anuncia su presencia en la LAN mediante el descubrimiento UDP existente.
3. Mobile localiza el PC, inicia sesión y obtiene un token.
4. La API valida el permiso del usuario antes de descubrir impresoras o enviar trabajos.
5. El backend enumera impresoras instaladas por Windows, incluyendo su nombre, puerto configurado y controlador.
6. El ticket de texto se convierte a un trabajo ESC/POS RAW y se envía al spooler de Windows.
7. La API devuelve el ID de trabajo de Windows; Mobile puede consultar su estado mientras siga en la cola.

El servicio continúa activo cuando se cambia de usuario dentro de Desktop y se detiene al cerrar definitivamente la aplicación.

## Endpoints

Todos los endpoints de impresión requieren Bearer token y uno de estos permisos: `services.create`, `pos.sale.create` o `pos.ticket.history`.

| Método | Ruta | Descripción |
|---|---|---|
| GET | `/v1/printing/status` | Estado del servicio local |
| GET | `/v1/printing/printers` | Impresoras instaladas, puerto y controlador |
| POST | `/v1/printing/jobs` | Enviar un ticket de texto |
| GET | `/v1/printing/jobs/{job_id}?printer_name=...` | Consultar estado de un trabajo |

Ejemplo de trabajo:

```json
{
  "printer_name": "POS-80",
  "lines": [
    "eShokFix",
    "COMPROBANTE DE SERVICIO",
    "Folio: EF-2601-0001",
    "Cliente: Cliente de prueba",
    "Total: $350.00",
    "Gracias por su preferencia"
  ],
  "paper_width": 80,
  "cut": true,
  "document_name": "Ticket eShokFix"
}
```

## Compatibilidad y límites

- La enumeración de impresoras y el envío RAW requieren Windows y el paquete `pywin32`.
- La impresora debe aparecer instalada en Windows y tener un puerto configurado por su controlador, por ejemplo USB001.
- El envío RAW está destinado a impresoras térmicas compatibles con ESC/POS. No todos los modelos ni todos los controladores aceptan los mismos comandos.
- Se admiten anchos de 58 mm y 80 mm, con texto ajustado al ancho y corte opcional.
- La API acepta texto, no comandos ESC/POS arbitrarios enviados por el teléfono. El servicio genera los comandos de control.
- Si el PC está apagado o la API no está disponible, Mobile debe ofrecer PDF o impresión directa por Bluetooth como alternativa.

## Seguridad de red

La API local utiliza la autenticación existente de eShokFix. No se debe publicar el puerto 8765 directamente en Internet ni crear reglas de port-forwarding. En Windows, el firewall debe permitir el servicio solo en el perfil de red privada del taller. El descubrimiento LAN anuncia la dirección del PC, pero no concede acceso: la autenticación y los permisos siguen siendo obligatorios.

Antes de producción deben ejecutarse pruebas en el PC real con cada familia de impresoras y verificar impresión, corte, caracteres españoles, desconexión USB, impresora apagada, reintentos y consulta de trabajos.
