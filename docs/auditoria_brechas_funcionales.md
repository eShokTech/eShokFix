# Auditoría inicial de brechas funcionales de eShokFix

Rama auditada: `work/fidelidad`.

Esta lista se obtiene de los servicios y catálogos consultados en el código. Es una lista de candidatos a implementar, no significa que cada función esté totalmente ausente en todas las capas. Antes de modificar una función, comprobar UI, servicio, migración y pruebas para evitar duplicar trabajo ya completado.

## Infraestructura existente que conviene reutilizar

- `service_order_service`: ciclo de vida, estados, folios, consulta y actualización de expedientes.
- `diagnosis_service`: lectura y guardado del diagnóstico con validación del estado.
- `evidence_service`: registro, consulta, actualización y eliminación de metadatos de evidencia.
- `permission_service`: catálogo central de permisos y comprobación por usuario.
- `auth_service`: autenticación local y verificación de contraseñas.
- `notification_service`: notificaciones del sistema.
- Vistas existentes de expediente, evidencia, línea de tiempo, inventario, POS normal, caja, reportes y garantías.

## Brechas marcadas explícitamente en el catálogo de permisos

El propio `permission_service.py` etiqueta estas acciones como pendientes de implementar o pendientes en la interfaz:

| Área | Acción pendiente señalada en código | Qué debe completarse |
|---|---|---|
| Expedientes | `services.cancel` | Flujo de cancelación con validación de estado, motivo, permisos, auditoría y tratamiento de anticipos/movimientos vinculados. |
| POS ventas | `pos.discount.apply` | Descuento manual con límites y permiso explícito. |
| POS ventas | `pos.price.override` | Cambio autorizado de precio durante la venta, con motivo y trazabilidad. |
| POS ventas | `pos.sale.cancel` | Cancelación/anulación ligada a reversos financieros e inventario, sin borrar el historial. |
| POS ventas | `pos.sale.return` | **No tratar como módulo ausente:** ya existen `normal_return_service.py` y `normal_return_view.py`. Confirmar que el permiso se aplica al abrir/procesar la devolución y que las pruebas cubren caja, inventario y repetición de solicitudes. El comentario del catálogo parece desactualizado. |
| POS Técnico | `technical_pos.price.override` | Ajuste controlado del precio técnico con permisos y registro del motivo. |
| Inventario | `inventory.product.deactivate` | Desactivar productos sin romper historial, ventas o expedientes existentes. |
| Caja | `cash.cut.reopen` | Reapertura controlada de corte, motivo obligatorio, permisos y trazabilidad. |
| Garantías | `warranties.resolve` | Resolver/cerrar reclamaciones con resultado, responsable y vínculo al expediente original. |
| Garantías | `warranties.conditions.edit` | Administrar condiciones sin cambiar retroactivamente garantías ya emitidas. |
| Configuración | `settings.payments.manage` | Administrar métodos de pago y monedas, con validación y conservación del historial. |

## Orden recomendado

1. **Completar cancelación/anulación de ventas** si la auditoría confirma que sigue ausente. La devolución parcial ya tiene vista y servicio, por lo que primero hay que comprobar permisos y cobertura de pruebas, no reconstruirla.
2. **Reapertura de cortes:** requiere controles estrictos y no debe modificar silenciosamente operaciones cerradas.
3. **Resolución de garantías:** conecta expediente, evidencia, cliente, piezas y decisiones de reparación.
4. **Administración de métodos de pago/monedas:** necesario antes de ampliar los flujos de cobro a una API o móvil.
5. **Ajustes comerciales y desactivación de productos:** completar precios, descuentos y ciclo de vida del catálogo.
6. **API móvil de lectura:** autenticación y consulta de órdenes con permisos del usuario.
7. **Diseño móvil y captura de evidencia:** flujo vertical móvil-escritorio antes de habilitar operaciones financieras móviles.

## Regla de implementación

Cada brecha se trabaja como una unidad vertical:
- permiso y autorización en el servicio;
- validación de reglas de negocio;
- persistencia transaccional y auditoría;
- interfaz conectada;
- pruebas de éxito, rechazo, reverso y duplicación;
- revisión de impacto en los módulos que consumen el dato.

No reimplementar módulos que ya funcionan. Completar solamente las brechas confirmadas al inspeccionar su implementación actual.
