# Plan de cierre de beta de escritorio eShokFix

Fecha: 1 de noviembre de 2026

## Alcance de esta rama

Esta rama (beta/desktop-100) se dedica exclusivamente a la aplicación de escritorio Windows de eShokFix. La app móvil queda separada y en pausa. Se conserva el trabajo de comunicación PC ↔ móvil existente, pero no se agregan tareas móviles a este cierre ni se condiciona la beta PC a terminar Flutter, sincronización móvil u operación remota.

Rama de referencia de escritorio: work/fidelidad.
Base de trabajo: commit 8a58c43fcff5e49570ba21c0c3bfe335cc301555.

## Inventario de módulos de escritorio encontrados

La base contiene vistas y servicios para:
- Inicio / dashboard.
- Clientes y equipos.
- Servicios y expedientes, estados, diagnóstico, cotización, evidencia y línea de tiempo.
- Catálogo de reparaciones y variantes.
- Inventario, categorías, precios, costos, existencias e historial.
- POS normal, pagos múltiples, fidelidad, promociones y devoluciones.
- POS de reparación / POS técnico, piezas, costos y rentabilidad.
- Caja, movimientos y cortes.
- Garantías, reglas e historial.
- Reportes.
- Configuración comercial, tickets y catálogo.
- Usuarios, roles y permisos.
- Notificaciones y auditoría.

La existencia de una vista o servicio no se considera prueba suficiente de que el flujo esté terminado. Cada flujo debe verificarse en UI, servicio, persistencia, permisos, auditoría y pruebas.

## Brechas explícitas detectadas en el catálogo de permisos

El catálogo app/services/permission_service.py todavía marca como pendientes:
- services.cancel: cancelación de expedientes desde la interfaz.
- pos.discount.apply: descuento manual autorizado en POS normal.
- pos.price.override: cambio autorizado de precio de venta con motivo.
- pos.sale.cancel: anulación de venta con reversos y conservación histórica.
- pos.sale.return: la lógica y la vista de devoluciones existen; falta confirmar y cerrar la aplicación del permiso y cobertura integral de caja, inventario e idempotencia.
- technical_pos.price.override: excepción de precio técnico con permiso y trazabilidad.
- inventory.product.deactivate: desactivación lógica de productos.
- cash.cut.reopen: reapertura controlada de cortes.
- warranties.resolve: resolución de reclamaciones de garantía.
- warranties.conditions.edit: edición de condiciones sin alterar garantías históricas emitidas.
- settings.payments.manage: administración validada de métodos de pago y monedas.

Estas marcas son pistas verificables, no autorización para duplicar funciones. Antes de implementar cada punto se debe inspeccionar el flujo actual y sus pruebas.

## Plan de trabajo para beta PC

### PC-0. Línea base y estabilidad
- [x] Crear rama aislada beta/desktop-100 desde work/fidelidad.
- [ ] Ejecutar suite completa en la rama de escritorio y registrar resultado.
- [ ] Compilar/arrancar aplicación Windows desde instalación limpia.
- [ ] Verificar migraciones desde una base anterior y creación de base nueva.
- [ ] Revisar logs, excepciones silenciosas, placeholders y acciones que solo muestran mensajes.
- [ ] Confirmar estrategia de backup y recuperación de SQLite antes de beta.

### PC-1. Expedientes y operación técnica
- [ ] Revisar ciclo completo: alta de cliente/equipo, expediente, diagnóstico, cotización, anticipo, estados, evidencia, entrega y garantía. El botón de historial del equipo ya consulta expedientes reales, estado y garantía vigente, y permite abrir el más reciente.
- [x] Implementar cancelación segura desde Servicios: estado permitido por el servicio de dominio, permiso específico, motivo obligatorio, confirmación y usuario responsable en historial. [ ] Validar tratamiento de anticipos/operaciones vinculadas en pruebas integrales.
- [ ] Verificar múltiples reparaciones, piezas del cliente, piezas externas, asignación de técnico y POS técnico.
- [ ] Verificar correcciones técnicas cerradas mediante reversión/corrección auditable, nunca sobrescritura silenciosa.

### PC-2. Inventario y POS normal
- [ ] Verificar catálogo, SKU, categorías, costos, precios, stock, entradas/salidas/ajustes e historial.
- [ ] Completar descuentos manuales únicamente con permiso y motivo, sin saltarse promociones/fidelidad.
- [ ] Completar override de precio con autorización y registro del valor anterior/nuevo y motivo.
- [ ] Completar anulación de venta usando reversos financieros y movimientos compensatorios de inventario.
- [ ] Auditar devoluciones existentes: permiso, límites por cantidades ya devueltas, pagos/reembolso, caja, inventario, repetición y rollback.
- [ ] Verificar tickets e historial de tickets, reimpresión y consistencia de importes. Se agregó persistencia SQLite para tickets pendientes (migración 050), recuperación/cambio de ticket, guardado con nombre, eliminación confirmada y reimpresión del último ticket de venta desde el historial. Falta validar la experiencia Qt/Windows, permisos y recuperación ante datos históricos dañados.

### PC-3. Caja y finanzas
- [ ] Verificar pagos mixtos, monedas, tipo de cambio histórico, cambio, referencias y métodos.
- [ ] Verificar conciliación de movimientos y cortes con ventas, reparaciones, devoluciones y reversos. F7/F8 del POS ahora abren el registro real de entradas/salidas del módulo Caja.
- [ ] Implementar reapertura/corrección de corte con permiso, motivo, trazabilidad y recálculo consistente, sin borrar el corte anterior.
- [ ] Verificar cierres parciales, diferencia de caja y reportes financieros.

### PC-4. Garantías
- [ ] Verificar que la garantía se emita solo en entrega/cierre y conserve snapshot histórico.
- [ ] Implementar resolución de reclamación: resultado, responsable, motivo, evidencia, expediente original y auditoría.
- [ ] Implementar edición de condiciones para garantías futuras sin modificar condiciones ya emitidas.
- [ ] Verificar garantías de mano de obra y pieza, vigencia, vencimiento y consulta visual.

### PC-5. Configuración y administración
- [ ] Implementar administración de métodos de pago y monedas con validación y compatibilidad histórica.
- [ ] Verificar reglas comerciales, fidelidad, promociones y crédito, incluyendo límites y no aplicación arbitraria desde POS.
- [ ] Verificar catálogo de reparaciones/variantes y reglas de garantía.
- [ ] Verificar usuarios, roles, permisos individuales, último administrador y cambio obligatorio de contraseña.
- [ ] Verificar tickets, notificaciones y auditoría.

### PC-6. Reportes y cierre de beta
- [ ] Contrastar reportes con consultas de origen para ventas, reparaciones, inventario, caja, devoluciones y rentabilidad.
- [ ] Exportaciones verificadas y protegidas por permisos.
- [ ] Pruebas de integración de flujos completos y regresión.
- [ ] Prueba manual en Windows con perfiles ADMIN, CAJERO y TECNICO.
- [ ] Instalador/paquete de beta, versión, notas de cambios y procedimiento de actualización.
- [ ] Checklist de aceptación firmado antes de declarar beta PC al 100%.

## Criterios de aceptación

La beta PC no se declara completa solo porque abra o pasen pruebas unitarias. Debe:
1. Permitir ejecutar los flujos esenciales completos desde la interfaz.
2. Respetar permisos en interfaz y servicio.
3. Conservar historial financiero y de inventario mediante reversos/correcciones auditables.
4. No tener botones críticos sin acción, placeholders ni errores silenciosos.
5. Pasar la suite de pruebas y las pruebas de integración de los flujos críticos.
6. Instalarse y arrancar en Windows desde un entorno limpio, con migraciones y recuperación verificadas.
7. Mantener datos reales protegidos y probar primero con copia de base de datos.

## Fuera de alcance de esta beta PC

- Terminar la aplicación Android/Flutter.
- Sincronización offline bidireccional completa.
- Acceso remoto por Internet o despliegue cloud.
- Funciones futuras de IA/Emme y automatizaciones no esenciales para la operación del taller.

La comunicación LAN PC ↔ móvil que ya existe se conserva; no se modifica salvo que una corrección de escritorio requiera mantener compatibilidad.
