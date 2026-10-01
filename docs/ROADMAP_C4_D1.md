## Catálogo de reparaciones y garantías

La arquitectura de reparaciones queda congelada de esta forma:

- El taller administra su propio catálogo desde Configuración.
- El sistema precarga únicamente reparaciones básicas: Cambio de pantalla, Cambio de batería, Cambio de centro de carga, Diagnóstico y Software.
- Las reparaciones personalizadas pueden agregarse sin modificar el código.
- Centro de carga admite variantes iniciales: Tipo C, V8, Pieza completa y Pin de carga.
- Cada reparación o variante define únicamente si aplica garantía y cuántos días.
- La garantía se calcula por días, tomando como inicio la entrega definitiva.
- La selección de reparación se guarda explícitamente en el expediente. La resolución por texto queda únicamente como compatibilidad legacy para expedientes antiguos.
- Las reparaciones/variantes no se eliminan físicamente, se desactivan para preservar historial.

# eShokFix Roadmap Actualizada

Fecha de actualización: 25 de septiembre de 2026

## Estado actual
- C4/D1 actual: bloques financieros, garantías, POS Reparación, cierre, POS Técnico, cortes, auditoría y POS Normal implementados; suite completa validada con 74/74 tests.
- Checkpoint operativo: 74/74 tests pasando en `c4-operacion`.
- Última validación local: `python -m pytest` → `74 passed in 1.60s`.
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

### Apartado 4. Servicios / Órdenes / Estados
**Estado: ARQUITECTURA DEFINIDA / CONGELADO**

- Los estados son principalmente una ayuda visual y operativa.
- No se convierten en un sistema complejo de permisos, roles o flujos obligatorios.
- Sirven para identificar rápidamente en qué proceso se encuentra un equipo, especialmente en talleres con técnico y recepcionista.
- En un taller administrado por una sola persona, el dueño/técnico simplemente actualiza el estado hasta `LISTO` para habilitar Entregar/Cobrar.
- Estados internos actuales: `REGISTRADO`, `DIAGNÓSTICO`, `ESPERANDO AUTORIZACIÓN`, `EN REPARACIÓN`, `LISTO`, `ENTREGADO`, `CANCELADO`.
- La representación visual simplificada puede mostrar: `RECIBIDO`, `EN PROCESO`, `LISTO`, `ENTREGADO`.
- `LISTO` significa reparación terminada y preparada para entrega/cobro.
- El flujo `LISTO → Entregar/Cobrar → POS → cierre financiero → ENTREGADO` es el camino de entrega.
- `ENTREGADO` es terminal para cambios operativos.
- Fuera de Expediente, no se requiere un botón independiente de Estado; los controles de estado deben poder activarse directamente.
- El comportamiento visual dentro de Expediente queda sin cambios por ahora.
- Los permisos quedan reservados para acciones sensibles como configuración, excepciones de garantía, cancelaciones/reversiones, promociones y administración.

### Apartado 5. Garantías
**Estado: IMPLEMENTACIÓN EN PROGRESO**

#### Reglas
- La garantía se define directamente según el tipo de reparación/servicio seleccionado.
- No se dependerá principalmente de interpretar texto libre para detectar qué garantía corresponde.
- Cada tipo de reparación puede tener una regla configurable por el taller.
- La regla define duración y si el servicio tiene o no garantía.
- Ejemplos de referencia actuales: pantalla 90 días, batería 90 días, centro de carga 30 días, software 7 días, diagnóstico sin garantía.
- Las reglas pueden cambiar para servicios futuros sin modificar garantías históricas.
- 0 días significa sin garantía.

#### Condiciones
- Cada regla de garantía tendrá condiciones escritas configurables por el taller.
- El texto puede indicar qué cubre y qué no cubre.
- Ejemplo: defecto de la pantalla sí; golpes, caídas, humedad, líquidos, presión, daño físico o manipulación de terceros no.
- Las condiciones efectivamente aplicadas se copian a la garantía histórica del servicio.
- El texto de garantía debe poder imprimirse en el ticket.

#### Aplicación
- La garantía oficial nace únicamente durante el cierre definitivo de la reparación.
- Las condiciones configuradas por reparación/variante se copian al registro histórico al aplicar la garantía.
- La garantía aplicada pertenece al servicio realizado, no al cliente ni al equipo.
- La información histórica debe conservar días otorgados, fecha de inicio, fecha de vencimiento y condiciones originales.
- Un cambio posterior en Configuración no modifica garantías anteriores.
- Un override administrativo queda sujeto a auditoría.

#### Consulta y visual
- Debe poder consultarse si la garantía está vigente, vencida o si el servicio no tiene garantía.
- Mostrar fecha de inicio, fecha de vencimiento y días restantes.
- La visual aprobada será una línea de tiempo clara que muestre dónde comenzó la garantía, cuánto ha transcurrido y cuánto falta hasta el vencimiento.
- Ejemplo conceptual: `INICIO → avance actual → VENCIMIENTO`, acompañado de días restantes.
- La visual debe funcionar tanto para garantías vigentes como vencidas, mostrando claramente el punto de inicio y el final del periodo.
- La gráfica es parte de la experiencia funcional de garantía, no un adorno independiente.

#### Historial
- Cada garantía aplicada queda registrada.
- Las garantías anteriores no se sobreescriben.
- Una reparación posterior del mismo cliente/equipo genera su propia garantía.

### Apartado 6. POS Técnico / Rentabilidad
**Estado: ARQUITECTURA DEFINIDA / CONGELADO**

- POS Técnico es un módulo interno posterior al cobro. Su función es responder cuánto costó realmente la reparación y qué resultado dejó.
- Puede ser opcional o obligatorio según configuración del taller y puede completarse posteriormente cuando esté pendiente.
- Modelo simple permitido: costo $200 + ganancia $500 = venta $700.
- Resultado = venta - costos directos asociados a la reparación.
- Se permiten resultados negativos cuando representan una pérdida real.
- No se incluyen como costo directo gastos generales como renta, luz, préstamos, administración o impuestos.
- El taller puede trabajar con desglose de costos directos o con método por porcentaje, según configuración.
- La mano de obra, en modo de costos directos, es manual.
- Pueden existir pieza, mano de obra, consumibles, envío, comisiones, otros y conceptos personalizados. Los conceptos no utilizados no deben aparecer.
- POS Técnico mantiene una visual limpia. Los desgloses completos pueden aparecer en ticket interno y reportes, no necesariamente en la pantalla principal.
- Un expediente puede contener múltiples reparaciones. Cada reparación conserva sus propios costos, piezas y resultado, y el sistema puede mostrar resultado por reparación y acumulado del expediente.
- Cada reparación puede usar múltiples piezas y cantidades mayores a 1. Cuando corresponda, el mismo producto se consolida por cantidad.
- Las piezas de inventario usan la misma búsqueda de productos del POS normal. Al seleccionarlas, se asocian a la reparación, se descuenta inventario y se toma su costo histórico para esa utilización.
- Las piezas externas registran pieza, proveedor y costo, con cantidad cuando aplique. Un proveedor escrito manualmente queda solo en esa reparación. Los proveedores preconfigurados son opcionales.
- Cambios posteriores del costo de inventario no modifican el costo histórico de reparaciones anteriores.
- Una merma o daño de pieza durante una reparación se registra como movimiento de inventario y puede quedar asociado a la reparación; su costo puede formar parte del resultado real de esa reparación. No se crea un sistema paralelo de mermas dentro de POS Técnico.
- El técnico responsable se toma automáticamente del usuario que registra. Si quien registra es recepción, puede cambiarlo por un técnico previamente registrado.
- No se implementará por ahora medición de tiempo de reparación.
- La rentabilidad no se utilizará como sistema de presión, competencia o evaluación entre técnicos.
- Mientras esté pendiente/abierto, POS Técnico puede editarse normalmente. Una vez cerrado, las correcciones requieren permiso de administrador.
- Las correcciones conservan valor anterior, valor nuevo, dato/zona afectada, usuario, fecha y hora y motivo cuando corresponda. No sobrescriben el pasado.
- Si se corrige una pieza de inventario, se revierte el movimiento anterior y se aplica el nuevo movimiento correspondiente, manteniendo coherencia histórica.
- Si faltan datos/configuración para calcular rentabilidad, no se inventa un resultado. Se informa que la rentabilidad está pendiente y qué configuración falta.
- Todo lo numerable puede convertirse en estadísticas/gráficas. Todo lo descriptivo permanece como nota dentro del reporte de la venta/reparación.
- Las gráficas y métricas se muestran bajo demanda o cuando estén habilitadas. El sistema puede contener mucha información sin contaminar la visual principal.
- No se implementará rentabilidad por técnico como métrica de presión o evaluación.
- Las devoluciones pertenecen al POS normal de productos/artículos vendidos sin instalación. En reparaciones, un problema posterior se maneja mediante garantía y su aplicación cuando corresponda.
- La arquitectura debe ser extensible para agregar nuevos métodos de cálculo, costos, métricas, gráficas y reportes sin reconstruir POS Técnico desde cero.

### Apartado 7. Auditoría
**Estado: ARQUITECTURA DEFINIDA / CONGELADO**

La auditoría es una bitácora administrativa de integridad del sistema. Su objetivo es conservar evidencia de las acciones relevantes, especialmente aquellas que pueden afectar dinero, inventario, servicios, garantías, configuración, seguridad o integridad histórica.

#### Qué se registra
- Solo se registran acciones y cambios relevantes.
- Se registran operaciones financieras y cambios que afecten dinero.
- Se registran cancelaciones, reversiones, devoluciones y correcciones administrativas cuando correspondan.
- Se registran movimientos relevantes de inventario.
- Se registran correcciones de POS Técnico y cambios sobre información ya cerrada.
- Se registran excepciones o cambios administrativos de garantías.
- Se registran cambios relevantes de precios, promociones y configuración sensible.
- Se registran altas, bajas o cambios delicados de usuarios y permisos.
- Se registran otras acciones administrativas que puedan comprometer la integridad del sistema.
- No se registran acciones triviales de interfaz como abrir una pantalla, cambiar de pestaña, realizar búsquedas, seleccionar algo y cancelar, ni actividad visual sin efecto real.

#### Estructura del evento
Cada evento de auditoría conserva, cuando corresponda:
- Usuario que realizó la acción.
- Módulo/contexto.
- Entidad afectada.
- Acción realizada.
- Fecha y hora.
- Valor anterior y valor nuevo cuando exista un cambio.
- Referencia relacionada con la operación.
- Motivo, cuando la acción lo requiera.

#### Motivo obligatorio
El motivo no se solicita para absolutamente todo. Solo será obligatorio en acciones realmente delicadas, por ejemplo:
- Override de garantía.
- Reversión o devolución.
- Corrección de una operación ya cerrada.
- Corrección histórica de POS Técnico.
- Ajuste importante de inventario.
- Cambios sensibles de configuración.
- Cambios de usuarios/permisos.
- Cancelaciones administrativas delicadas.

Las acciones operativas normales, como notas, diagnóstico, estados o consultas, no deben convertirse artificialmente en trámites administrativos.

#### Consulta administrativa
- La bitácora completa se almacena internamente de forma unificada.
- La consulta visual pertenece al administrador.
- El administrador selecciona un único módulo/contexto para consultar en pantalla. No se mezclan dos módulos distintos en la misma vista de consulta.
- La selección debe permitir ver exactamente el contexto que el administrador busca.
- Se podrán aplicar filtros por fecha, usuario, acción, entidad y referencia cuando exista.
- La vista debe permitir abrir el detalle de un evento y consultar sus valores anterior/nuevo, usuario, fecha/hora, módulo, entidad, acción, referencia y motivo cuando aplique.

#### Integridad
- La auditoría es append-only.
- No se puede eliminar un evento desde el uso normal de la aplicación.
- Las correcciones nunca modifican ni sobrescriben el evento original; generan un nuevo evento relacionado.
- La bitácora debe conservar suficiente información para reconstruir qué ocurrió y quién realizó la acción.

#### Exportación y almacenamiento
- La auditoría podrá exportarse para respaldo, revisión o entrega administrativa.
- La exportación no implica borrar automáticamente la bitácora.
- Si en el futuro se requiere liberar espacio, deberá existir un proceso administrativo separado de archivo/liberación, con respaldo verificable y referencia al archivo generado antes de retirar datos del almacenamiento activo.
- El formato de exportación se decidirá durante la implementación según las necesidades reales del taller; una imagen puede ser una opción de representación, pero no se asume que siempre será el formato más eficiente para almacenamiento.

### Apartado 8. POS Normal / Productos
**Estado: ARQUITECTURA DEFINIDA / CONGELADO**

El POS Normal es independiente del POS de Reparación y está destinado a la venta de productos sin necesidad de un expediente de reparación.

#### Venta
- Permite buscar y seleccionar productos del inventario existente.
- Permite manejar cantidades.
- El precio de venta se toma del producto y queda conservado históricamente en la operación.
- Un cambio posterior del precio del producto no modifica ventas anteriores.
- El cliente es opcional.
- El POS Normal comparte el mismo motor financiero que el POS de Reparación.
- Puede manejar múltiples formas de pago según la configuración financiera.
- La moneda y el método de pago siguen las reglas generales del sistema.
- Una venta cerrada genera la operación financiera, registra pagos y realiza el movimiento correspondiente de inventario.
- Seleccionar un producto durante la captura no descuenta inventario; el descuento ocurre al cierre exitoso de la venta.
- Puede cobrar e imprimir o cobrar sin ticket mediante la infraestructura de impresión existente.

#### Inventario y piezas de reparación
- El inventario es único y compartido por el sistema; no se crea un inventario separado para POS Normal, Expediente o POS Técnico.
- Las piezas de reparación sí pueden provenir del inventario cuando estén disponibles.
- En Expediente/POS Técnico, una pieza seleccionada del inventario se asocia a la reparación correspondiente y conserva el costo histórico de esa utilización.
- El hecho de que una pieza pueda utilizarse en una reparación no convierte esa utilización en una venta del POS Normal.
- POS Normal vende productos directamente; Expediente/POS Técnico consume piezas del mismo inventario para una reparación.
- Los movimientos de inventario deben conservar trazabilidad histórica.

#### Promociones y descuentos
- Las promociones se conectan con las reglas de Cliente/Fidelidad/Promociones ya definidas.
- El POS no inventa ni permite un descuento libre que sustituya las reglas configuradas.
- Si existe un beneficio elegible, el sistema puede informarlo y aplicar el resultado permitido por la regla.
- Las ventas históricas conservan el beneficio aplicado.

#### Devoluciones
- Las devoluciones de productos vendidos directamente pertenecen al POS Normal.
- Una devolución no modifica silenciosamente la venta original.
- Debe generar los movimientos compensatorios correspondientes de dinero e inventario.
- Las devoluciones/correcciones relevantes quedan auditadas.
- Los problemas posteriores de una reparación se manejan mediante garantía, no como devolución del POS Normal.

#### Cancelación y operaciones cerradas
- Cancelar una captura antes del cierre no genera una operación financiera.
- Una operación ya cerrada no se edita para alterar el pasado.
- Una devolución, reversión o corrección posterior se realiza mediante movimientos compensatorios y conserva auditoría.

#### Verificador de precios
- El POS Normal tendrá un acceso rápido de mostrador para consultar precios sin iniciar una venta.
- Atajo inicial definido: F9.
- F6 abre una ventana flotante UI Glass.
- La ventana funciona como herramienta independiente, con foco directo en el campo de búsqueda.
- Permite escanear un código de barras o introducir manualmente el código.
- Al encontrar el producto muestra al menos nombre y precio actual.
- Permite consultar otro producto sin entrar al flujo de venta.
- No agrega productos al carrito.
- No genera operación financiera.
- No modifica inventario.
- No requiere cliente.
- Puede cerrarse rápidamente y devolver el control al flujo anterior.

#### Reportes y auditoría
- Las ventas de productos alimentan la infraestructura financiera, inventario, caja, auditoría y reportes comunes.
- Los reportes consumen los datos registrados y no reconstruyen las ventas desde la interfaz del POS.
- Las acciones administrativas relevantes del POS Normal quedan sujetas a la bitácora de auditoría.
- El POS Normal no contiene lógica de diagnóstico, expediente, garantía de reparación ni POS Técnico.

---

## Arquitectura aprobada C4/D1

**Nota de estructura:** la revisión funcional C4/D1 queda congelada en **9 apartados**. Reportes no constituye un apartado 10 independiente; permanece como capacidad transversal que consume los datos de las operaciones financieras, inventario, POS Técnico, auditoría y clientes.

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
- Permite ventas directas de productos del inventario existente.
- El inventario es único y compartido con Expediente/POS Técnico; no existe un inventario paralelo.
- Las piezas de reparación sí pueden salir del mismo inventario cuando se utilizan en una reparación, pero esa utilización no se convierte en una venta del POS Normal.
- Ventas, cantidades y precios históricos.
- Cliente opcional.
- Promociones según las reglas de Cliente/Fidelidad/Promociones.
- Devoluciones mediante movimientos compensatorios, sin alterar silenciosamente operaciones históricas.
- Comparte infraestructura financiera, caja, inventario, auditoría y reportes.
- Incluye Verificador de precios como herramienta rápida de mostrador mediante F9.
- El Verificador de precios abre una ventana flotante UI Glass, permite escaneo o captura de código y muestra el precio sin iniciar una venta ni modificar inventario.
- No contiene lógica de diagnóstico, expediente, garantía de reparación ni POS Técnico.

### 9. Promociones
- Solo clientes registrados pueden ser elegibles.
- Cliente ocasional no participa.
- Configuración por Admin.
- El sistema detecta elegibilidad y avisa; no aplica automáticamente el descuento.

### Reportes (capacidad transversal, no apartado adicional)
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
10. Reportes como capacidad transversal.
11. Cliente/Fidelidad/Promociones: desarrollo conforme a la revisión funcional y conexión posterior con POS.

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
- [ARQUITECTURA] Cliente/Fidelidad/Promociones congelada
- [ARQUITECTURA] Garantías congelada
- [ARQUITECTURA] POS Normal / Productos congelado
- [ARQUITECTURA] revisión funcional C4/D1 de 9 apartados congelada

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


## Arquitectura transversal: Notificaciones GlassUI

Las notificaciones no constituyen un apartado adicional del C4/D1. Son una capacidad transversal que consume eventos de los módulos existentes.

### Comportamiento aprobado
- El motor persiste cada evento con tipo, prioridad, fecha, mensaje, estado de lectura, cierre, destino, identificador de destino y acción.
- Un popup GlassUI emergente puede cerrarse con su pequeño X sin eliminar el registro.
- Toda notificación permanece disponible en el Centro de Notificaciones.
- Doble clic sobre una notificación abre directamente su destino.
- El contador Glass del encabezado representa las notificaciones pendientes.
- Cada evento lógico utiliza una clave única para no duplicar avisos en cada arranque.

### Disparadores registrados
- **Garantías:** 5 días antes de vencer y al llegar a su fecha final.
- **Expedientes:** equipo listo para entrega e información importante pendiente.
- **Almacenaje/espera:** periodo configurado excedido y futuras alertas de disposición.
- **Caja:** eventos financieros que requieran atención.
- **Inventario:** existencias bajas o situaciones que requieran atención.
- **Servicios:** cambios operativos relevantes.
- **Clientes:** situaciones que requieran atención.
- **Sistema/administración:** eventos administrativos relevantes.

Los tipos y destinos de estos eventos quedan registrados desde el motor inicial aunque los generadores de cada módulo se incorporen progresivamente.

### Garantías
- El Centro de Garantías permite consultar el historial completo.
- Doble clic abre el detalle histórico de la garantía.
- La garantía activa se comunica con una pulsación lenta y continua.
- La garantía vencida permanece estática.
- La configuración posterior del catálogo no reescribe garantías históricas ya aplicadas.

## Deuda visual para fase de pulido

- Reprogramar visual: algunas zonas presentan empalmes y GlassUI no está presente de forma pareja en todas las zonas.
- Aplicar GlassUI parejo para una interfaz más limpia y consistente.
- FALTAN más acciones en el POS.

**Nota:** estas correcciones visuales y acciones adicionales del POS se posponen deliberadamente para terminar primero la construcción funcional de la aplicación. No se consideran bloqueantes para continuar con el desarrollo del roadmap.
