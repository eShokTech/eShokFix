"""Catálogo central de permisos de acción para eShokFix.

Las secciones principales siempre son accesibles. Este catálogo solo contiene
acciones operativas, financieras, técnicas y administrativas.
"""

from app.database.database import get_connection


PERMISSION_GROUPS = {
    "Clientes": [
        ("clients.create", "Registrar clientes nuevos"),
        ("clients.edit", "Modificar datos de clientes"),
        ("clients.delete", "Eliminar clientes"),
        ("clients.add_device", "Registrar equipos adicionales a un cliente"),
    ],
    "Servicios y expedientes": [
        ("services.create", "Crear expedientes de reparación"),
        ("services.edit", "Modificar datos del expediente"),
        ("services.price.quote", "Establecer la cotización y el anticipo de una reparación"),
        ("services.price.override", "Autorizar una excepción o modificar una cotización ya establecida"),
        ("services.diagnosis.edit", "Modificar diagnóstico y notas técnicas"),
        ("services.status.change", "Cambiar estados del expediente"),
        ("services.technician.assign", "Asignar o cambiar al técnico responsable"),
        ("services.evidence.manage", "Agregar o modificar evidencias"),
        ("services.mark_ready", "Marcar una reparación como lista para entrega"),
        ("services.cancel", "Cancelar un expediente (pendiente de implementar en la interfaz)"),
        ("services.payment.collect", "Cobrar una reparación en POS"),
        ("services.promotion.apply", "Aplicar promociones predefinidas al cobro"),
        ("services.fidelity.apply", "Aplicar o retirar beneficios de Fidelidad en reparaciones"),
        ("services.warranty.override", "Cambiar manualmente la garantía de un cobro"),
        ("services.piece_source.customer", "Marcar una pieza como proporcionada por el cliente"),
    ],
    "POS de ventas": [
        ("pos.sale.create", "Registrar ventas"),
        ("pos.discount.apply", "Aplicar descuentos manuales en ventas (pendiente de implementar)"),
        ("pos.price.override", "Modificar precios de venta al cobrar (pendiente de implementar)"),
        ("pos.sale.cancel", "Cancelar o anular una venta (pendiente de implementar)"),
        ("pos.sale.return", "Procesar devoluciones (pendiente de implementar en la interfaz)"),
        ("pos.fidelity.apply", "Aplicar beneficios de Fidelidad en ventas"),
        ("pos.ticket.history", "Consultar historial y reimprimir tickets"),
    ],
    "POS Técnico": [
        ("technical_pos.finalize", "Finalizar la operación técnica de una reparación"),
        ("technical_pos.parts.manage", "Agregar, editar o retirar piezas de una reparación"),
        ("technical_pos.costs.manage", "Modificar costos y conceptos de mano de obra"),
        ("technical_pos.technician.assign", "Asignar al técnico responsable de la operación"),
        ("technical_pos.inventory.use", "Elegir piezas del inventario para una reparación"),
        ("technical_pos.supplier.use", "Registrar piezas compradas a proveedor"),
        ("technical_pos.price.override", "Modificar manualmente el precio final técnico (pendiente de implementar)"),
    ],
    "Inventario": [
        ("inventory.product.create", "Agregar productos o piezas al catálogo"),
        ("inventory.product.edit", "Editar datos de productos"),
        ("inventory.cost.view", "Consultar costos y márgenes de compra"),
        ("inventory.cost.edit", "Modificar costos de compra"),
        ("inventory.price.edit", "Modificar precios de venta del catálogo"),
        ("inventory.stock.adjust", "Registrar entradas, salidas o ajustes manuales de existencias"),
        ("inventory.category.manage", "Crear o administrar categorías"),
        ("inventory.product.deactivate", "Desactivar productos del catálogo (pendiente de implementar)"),
        ("inventory.history.view", "Consultar historial de movimientos y cambios de precio"),
    ],
    "Caja y cortes": [
        ("cash.movement.create", "Registrar entradas o salidas manuales de efectivo"),
        ("cash.cut.close", "Realizar y cerrar un corte de caja"),
        ("cash.cut.reopen", "Reabrir o corregir un corte ya cerrado (pendiente de implementar)"),
        ("cash.cut.detail.view", "Consultar el detalle completo de cortes anteriores"),
    ],
    "Garantías": [
        ("warranties.resolve", "Resolver o cerrar reclamaciones de garantía (pendiente de implementar)"),
        ("warranties.conditions.edit", "Modificar condiciones de una garantía (pendiente de implementar)"),
    ],
    "Reportes y auditoría": [
        ("reports.export", "Exportar reportes a archivos"),
        ("audit.view", "Consultar el registro de auditoría"),
    ],
    "Configuración y administración": [
        ("settings.inventory.edit", "Modificar opciones de inventario"),
        ("settings.tickets.edit", "Modificar formatos y políticas de tickets"),
        ("settings.promotions.manage", "Crear, editar o desactivar promociones"),
        ("settings.commercial_rules.manage", "Modificar reglas comerciales y Fidelidad"),
        ("settings.payments.manage", "Modificar métodos de pago y monedas (pendiente de implementar)"),
        ("settings.warranties.manage", "Modificar reglas de garantía"),
        ("settings.repair_catalog.manage", "Modificar catálogo de tipos y variantes de reparación"),
        ("users.manage", "Crear, editar y desactivar usuarios"),
        ("roles.manage", "Crear y modificar roles predefinidos"),
    ],
}

ALL_PERMISSION_KEYS = tuple(
    key for entries in PERMISSION_GROUPS.values() for key, _label in entries
)

ROLE_DEFAULTS = {
    "ADMIN": set(ALL_PERMISSION_KEYS),
    # El cajero atiende, captura y cobra. Solo puede aplicar beneficios ya configurados;
    # no puede introducir descuentos manuales ni alterar precios o costos.
    "CAJERO": {
        "clients.create", "clients.edit", "clients.add_device",
        "services.create", "services.payment.collect", "services.piece_source.customer",
        "services.promotion.apply", "services.fidelity.apply",
        "pos.sale.create", "pos.fidelity.apply", "pos.ticket.history",
        "cash.cut.close", "cash.cut.detail.view",
    },
    # El técnico trabaja expedientes y operación técnica, puede fijar la cotización inicial,
    # pero no altera cotizaciones ya establecidas ni administra caja o promociones.
    "TECNICO": {
        "clients.create", "clients.edit", "clients.add_device",
        "services.create", "services.edit", "services.price.quote", "services.diagnosis.edit",
        "services.status.change", "services.technician.assign",
        "services.evidence.manage", "services.mark_ready",
        "services.piece_source.customer",
        "technical_pos.finalize", "technical_pos.parts.manage",
        "technical_pos.costs.manage", "technical_pos.technician.assign",
        "technical_pos.inventory.use", "technical_pos.supplier.use",
    },
    # Personal personalizado parte sin acciones de riesgo autorizadas.
    "USER": set(),
}


def default_permissions_for_role(role: str) -> set[str]:
    return set(ROLE_DEFAULTS.get((role or "USER").upper(), ROLE_DEFAULTS["USER"]))


def get_user_permissions(user_id: int) -> set[str]:
    connection = get_connection()
    try:
        rows = connection.execute(
            "SELECT permission_key FROM user_permissions WHERE user_id = ? AND allowed = 1",
            (int(user_id),),
        ).fetchall()
        return {row[0] for row in rows if row[0] in ALL_PERMISSION_KEYS}
    finally:
        connection.close()


def has_saved_user_permissions(user_id: int) -> bool:
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT 1 FROM user_permissions WHERE user_id = ? LIMIT 1",
            (int(user_id),),
        ).fetchone()
        return row is not None
    finally:
        connection.close()


def replace_user_permissions(user_id: int, permissions) -> None:
    chosen = set(permissions or ())
    unknown = chosen.difference(ALL_PERMISSION_KEYS)
    if unknown:
        raise ValueError("Se intentó guardar un permiso desconocido.")

    connection = get_connection()
    try:
        exists = connection.execute(
            "SELECT id FROM users WHERE id = ?", (int(user_id),)
        ).fetchone()
        if not exists:
            raise ValueError("El usuario ya no existe.")

        connection.execute("DELETE FROM user_permissions WHERE user_id = ?", (int(user_id),))
        connection.executemany(
            """
            INSERT INTO user_permissions (user_id, permission_key, allowed, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            """,
            [(int(user_id), key, 1 if key in chosen else 0) for key in ALL_PERMISSION_KEYS],
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def has_permission(user, permission_key: str) -> bool:
    """Comprueba una acción; no se usa para decidir si una ventana puede abrirse."""
    if not user:
        return False
    role = str(user.get("role") or "USER").upper()
    if role == "ADMIN":
        return True
    if permission_key not in ALL_PERMISSION_KEYS:
        return False

    user_id = user.get("id")
    if user_id is not None:
        # Una configuración individual guardada siempre tiene prioridad sobre el rol.
        # Así, dos cuentas con el mismo rol pueden tener permisos distintos.
        connection = get_connection()
        try:
            has_individual = connection.execute(
                "SELECT 1 FROM user_permissions WHERE user_id = ? LIMIT 1",
                (int(user_id),),
            ).fetchone()
            if has_individual:
                row = connection.execute(
                    "SELECT allowed FROM user_permissions WHERE user_id = ? AND permission_key = ?",
                    (int(user_id), permission_key),
                ).fetchone()
                return bool(row[0]) if row is not None else False
        finally:
            connection.close()

    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT allowed FROM role_permissions WHERE role_key = ? AND permission_key = ?",
            (role, permission_key),
        ).fetchone()
        if row is not None:
            return bool(row[0])
        any_saved = connection.execute(
            "SELECT 1 FROM role_permissions WHERE role_key = ? LIMIT 1",
            (role,),
        ).fetchone()
        if any_saved:
            return False
    finally:
        connection.close()
    return permission_key in default_permissions_for_role(role)
