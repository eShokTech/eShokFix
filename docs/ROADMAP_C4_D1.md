# eShokFix Roadmap Actualizada

Fecha de actualización: 25 de septiembre de 2026

## Estado actual
- Base funcional: F0 → C3 Evidencia.
- Rama de trabajo: `c3-evidencia`.
- Rama protegida: `recovery/fix-before-valora`.
- La rama protegida NO debe modificarse.
- Siguiente trabajo aprobado: mega actualización C4/D1 financiera y POS.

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
