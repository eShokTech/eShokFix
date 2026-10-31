# Auditoría inicial de brechas funcionales de eShokFix

Rama base de la auditoría: `work/fidelidad`.

Esta lista se obtiene de los servicios y catálogos consultados en el código. Es una lista de candidatos a implementar, no significa que cada función esté totalmente ausente en todas las capas. Antes de modificar una función, comprobar UI, servicio, migración y pruebas para evitar duplicar trabajo ya completado.

## Infraestructura existente que conviene reutilizar

- `service_order_service`: ciclo de vida, estados, folios, consulta y actualización de expedientes.
- `diagnosis_service`: lectura y guardado del diagnóstico con validación del estado.
- `evidence_service`: registro, consulta, actualización y eliminación de metadatos de evidencia.
- `permission_service`: catálogo central de permisos y comprobación por usuario.
- `auth_service`: autenticación local y verificación de contraseñas.
- `notification_service`: notificaciones del sistema.
- Vistas existentes de expediente, evidencia, línea de tiempo, inventario, POS normal, caja, reportes y garantías.

## Brechas señaladas en el catálogo de permisos

El propio `permission_service.py` etiqueta estas acciones como pendientes de implementar o pendientes en la interfaz:

| Área | Acción pendiente señalada en código | Qué debe completarse |
|---|---|---|
| Expedientes | `services.cancel` | Flujo de cancelación con validación de estado, motivo, permisos, auditoría y tratamiento de anticipos/movimientos vinculados. |
| POS ventas | `pos.discount.apply` | Descuento manual con límites y permiso explícito. |
| POS ventas | `pos.price.override` | Cambio autorizado de precio durante la venta, con motivo y trazabilidad. |
| POS ventas | `pos.sale.cancel` | Cancelación/anulación ligada a reversos financieros e inventario, sin borrar el historial. |
| POS ventas | `pos.sale.return` | No tratar como módulo ausente: ya existen `normal_return_service.py` y `normal_return_view.py`. Confirmar que el permiso se aplica y que las pruebas cubren caja, inventario y repetición de solicitudes. |
| POS Técnico | `technical_pos.price.override` | Ajuste controlado del precio técnico con permisos y registro del motivo. |
| Inventario | `inventory.product.deactivate` | Desactivar productos sin romper historial, ventas o expedientes existentes. |
| Caja | `cash.cut.reopen` | Reapertura controlada de corte, motivo obligatorio, permisos y trazabilidad. |
| Garantías | `warranties.resolve` | Resolver/cerrar reclamaciones con resultado, responsable y vínculo al expediente original. |
| Garantías | `warranties.conditions.edit` | Administrar condiciones sin cambiar retroactivamente garantías ya emitidas. |
| Configuración | `settings.payments.manage` | Administrar métodos de pago y monedas, con validación y conservación del historial. |

## Orden recomendado

1. Completar cancelación/anulación de ventas si la auditoría confirma que sigue ausente.
2. Reapertura de cortes con controles estrictos.
3. Resolución de garantías conectada con expediente, evidencia, cliente y piezas.
4. Administración de métodos de pago/monedas.
5. Ajustes comerciales y desactivación de productos.
6. Completar API móvil, incluyendo las operaciones necesarias.
7. Diseñar captura de evidencia y sincronización offline-first antes de habilitar operaciones financieras móviles.

## Regla de implementación

Cada brecha se trabaja como una unidad vertical: permiso y autorización en el servicio; validación de negocio; persistencia transaccional y auditoría; interfaz conectada; pruebas de éxito, rechazo, reverso y duplicación; revisión del impacto en módulos consumidores.

No reimplementar módulos que ya funcionan. Completar solamente las brechas confirmadas al inspeccionar su implementación actual.
