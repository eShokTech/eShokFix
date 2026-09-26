# eShokFix Roadmap Actualizada

Fecha de actualización: 25 de septiembre de 2026

## Estado actual
- Base funcional: F0 → C3 Evidencia.
- Rama de trabajo: `c3-evidencia`.
- Rama protegida: `recovery/fix-before-valora`.
- La rama protegida NO debe modificarse.
- Siguiente trabajo aprobado: mega actualización C4/D1 financiera y POS.

## Revisión funcional por apartados

Esta revisión descompone C4/D1 en apartados funcionales más pequeños. El objetivo es validar primero la arquitectura y las reglas de negocio antes de implementar nuevas piezas.

### Apartado 1. Dinero y monedas
**Estado: BASE CORRECTA / CONGELADO**

- Moneda principal del sistema: MXN.
- El expediente puede conservar su moneda base.
- Un pago tiene su propia moneda.
- Efectivo puede recibirse en MXN o USD.
- Tarjeta y transferencia operan en MXN.
- El tipo de cambio operativo es decidido por el taller desde Configuración.
- El tipo de cambio operativo se utiliza en POS y queda guardado históricamente en cada pago.
- Información externa, por ejemplo Banxico, será únicamente referencial/visual.
- Una referencia externa jamás modifica precios, cobros, operaciones históricas ni el tipo de cambio operativo.
- Internet no debe ser dependencia del funcionamiento del POS.

### Apartado 2. Pagos y movimientos de caja
**Estado: BASE CORRECTA / DEUDA FUTURA EN REVERSOS Y DEVOLUCIONES**

- POS → `RepairPaymentLine` → `FinancialPayment` → `CashMovement`.
- Se permiten múltiples pagos en una misma operación.
- Método de pago y moneda son conceptos separados.
- Se conserva importe recibido, importe aplicado, cambio, moneda, tipo de cambio y referencia.
- Transferencia y tarjeta pueden conservar referencia.
- El cambio genera movimiento de caja correspondiente.
- Las operaciones cerradas no deben editarse para alterar el pasado.
- Correcciones, cancelaciones o devoluciones futuras deben realizarse mediante movimientos compensatorios/reversos y conservar auditoría.
- Falta implementar formalmente el flujo completo de reversos/devoluciones.

### Apartado 3. Cliente / Fidelidad / Promociones / Descuentos
**Estado: ARQUITECTURA DEFINIDA / IMPLEMENTACIÓN PENDIENTE / CONGELADO**

La fidelidad pertenece al módulo **Clientes**. No será un campo de descuento editable desde POS.

#### En Clientes
- Mostrar comportamiento del cliente mediante información y gráficas.
- Mostrar promociones activas/disponibles únicamente cuando existan.
- Mostrar promociones y beneficios que ya fueron aplicados.
- Si el cliente no tiene promociones disponibles, no se mostrará una sección vacía o artificial; se mantiene principalmente la información de comportamiento.
- La fidelidad debe ser informativa y útil para entender la relación del cliente con el taller.

#### En Configuración
- El taller/Admin define las reglas de fidelidad y promociones.
- Las condiciones, vigencia, restricciones y beneficio pertenecen a la promoción/regla, no al cliente como descuento fijo.
- No se debe permitir que el cajero invente o modifique manualmente el descuento desde POS.

#### Motor de fidelidad
- El sistema determina si un cliente cumple las condiciones.
- Una promoción elegible se presenta como beneficio disponible.
- POS recibe el resultado de elegibilidad.
- POS informa y permite aplicar la promoción, pero no modifica sus reglas.
- La aplicación queda registrada históricamente con la promoción/beneficio, importe descontado, operación y fecha.
- Cambiar una promoción posteriormente no modifica las ventas históricas.

#### Relación con el POS actual
- La infraestructura financiera existente ya soporta descuento dentro del cálculo de la operación.
- El descuento actual del POS no se convierte todavía en un motor de fidelidad.
- Primero se construye Cliente/Fidelidad/Promociones y después se conecta su resultado al POS.
- No se agrega un campo libre de descuento al POS.

### Apartado 4. Pendiente de revisión
**Estado: POR REVISAR**

### Apartado 5. Pendiente de revisión
**Estado: POR REVISAR**

### Apartado 6. Pendiente de revisión
**Estado: POR REVISAR**

### Apartado 7. Pendiente de revisión
**Estado: POR REVISAR**

### Apartado 8. Pendiente de revisión
**Estado: POR REVISAR**

---

## Arquitectura aprobada C4/D1

### 1. Infraestructura financiera
- Operaciones financieras unificadas para reparaciones y productos.
- Pagos múltiples por operación.
- Movimientos de caja.
- Transacciones atómicas.
- El anticipo capturado en expediente no genera movimiento POS independiente; se reconoce dentro del cierre definitivo de la reparación.

### 2. POS Reparación
- Experiencia separada del POS normal.
- Se abre desde `LISTO → ENTREGAR`.
- Cobro final obligatorio para entregar.
- Pagos combinados y divisas mixtas opcionales según configuración.
- Cálculo visual de cambio.
- Cancelar POS NO cancela la reparación y la devuelve a `LISTO`.
- `COBRAR E IMPRIMIR` y `COBRAR SIN TICKET` usan el mismo cierre contable; únicamente cambia la impresión.

### 3. Cierre definitivo
- Único punto que puede convertir `LISTO` en `ENTREGADO`.
- Cierre atómico: operación financiera + pagos + reconocimiento del anticipo + garantía oficial + estado + historial + auditoría.
- Si falla una parte, rollback completo.

### 4. Garantías
- La garantía oficial nace únicamente en el cierre definitivo.
- Reglas configurables por tipo de reparación.
- Ejemplos: pantalla 90 días, batería 90, centro de carga 30, software 7, diagnóstico sin garantía.
- Técnico/cajero no puede alterar libremente la garantía.
- Admin puede hacer override, con auditoría.
- Se conserva historial de garantías.

### 5. POS Técnico
- Módulo interno posterior al cobro.
- Captura costo real de pieza y otros costos definidos por el negocio.
- Motor configurable: costo + fijo, costo + porcentaje, porcentaje de venta y futuras distribuciones.
- Puede omitirse temporalmente.
- Antes de cualquier corte, el sistema detecta pendientes y permite resolverlos dentro del propio corte.

### 6. Cortes y caja
- El negocio decide cuándo cortar: diario, semanal o cuando quiera.
- El sistema no obliga una frecuencia.
- Todo corte revisa automáticamente pendientes de POS Técnico.
- Pagos y movimientos consumen el motor financiero común.

### 7. Auditoría
- Bitácora administrativa, append-only.
- Registra cambios y operaciones relevantes de todo el sistema.
- Usuario, módulo, entidad, acción, fecha/hora, valores anterior/nuevo, referencia y motivo cuando aplique.
- Admin-only.
- Las correcciones generan nuevos eventos, no modifican el pasado.

### 8. POS Normal / Productos
- POS separado de Reparación.
- Ventas de productos.
- Inventario.
- Promociones.
- Devoluciones.
- Reportes.
- Comparte infraestructura financiera, caja y auditoría.

### 9. Promociones
- Solo clientes registrados pueden ser elegibles.
- Cliente ocasional no participa.
- Configuración por Admin.
- El sistema detecta elegibilidad y avisa; no aplica automáticamente el descuento.

### 10. Reportes
- Ventas de productos y reparaciones separables o combinables.
- Métodos de pago, monedas, cortes, costos técnicos, utilidad, técnicos, usuarios y clientes.
- Los reportes consumen la infraestructura financiera y no recalculan dinero desde vistas.

## Orden de implementación aprobado
1. Bloque A: infraestructura financiera.
2. Bloque B: reglas de garantía.
3. Bloque C: POS Reparación.
4. Bloque D: cierre definitivo.
5. Bloque E: ticket/impresión.
6. Bloque F: POS Técnico.
7. Bloque G: cortes y pendientes técnicos.
8. Bloque H: auditoría.
9. D1 ampliado: POS normal/productos.
10. Reportes.

## Migraciones previstas
- 011 financial_operations
- 012 financial_payments
- 013 cash_movements
- 014 cash_cuts
- 015 warranty_rules
- 016 technical_costs
- 017 cost_calculation_rules
- 018 audit_log
- 019 promotions
- 020 price_change_history

Los nombres/números pueden consolidarse durante implementación si la estructura final lo justifica, sin alterar las migraciones 001–010 ya aplicadas.

## Checkpoints Git previstos
- [PROGRESO-C4] infraestructura financiera
- [PROGRESO-C4] POS reparación funcional
- [CHECKPOINT-C4] cierre definitivo de reparación
- [PROGRESO-C4] POS técnico
- [PROGRESO-C4] cortes y pendientes técnicos
- [PROGRESO-C4] auditoría
- [COMPLETADO-C4] cierre de mega actualización C4
- [TRANSICIÓN-C4] entrada a D1 POS normal

## Fuera de este bloque
- Emme.
- Valora.
- Almacenaje/cobros por abandono.
- Módulo completo de reclamaciones de garantía.
- Reconocimiento facial.

Estas piezas consumirán la arquitectura nueva posteriormente.


## Implementación posterior a entrega

- ENTREGADO es terminal para cambios operativos.
- Se eliminó la reapertura de expedientes entregados.
- Una reparación posterior se captura como un expediente nuevo usando el mismo cliente/equipo como contexto inicial.
- Desde LISTO existe un acceso dedicado Entregar / cobrar que abre POS Reparación sin convertir ENTREGAR en una transición normal.
- Cancelar POS conserva el expediente en LISTO.
- Cobrar finaliza de forma atómica y lleva el expediente a ENTREGADO, registra operación financiera, pagos, caja y garantía oficial.
- El POS admite múltiples líneas de pago, métodos configurados, MXN/USD y tipo de cambio por línea.
