from PySide6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox, QSpinBox,
    QDoubleSpinBox, QCheckBox, QWidget, QScrollArea, QFrame,
    QListWidget, QListWidgetItem, QStackedWidget
)
from PySide6.QtCore import Qt, QTimer

from app.database.database import get_connection
from app.services.permission_service import has_permission
from app.services.repair_type_service import get_repair_type
from app.services.inventory_service import get_inventory_items
from app.services.evidence_service import get_service_order_evidence_count
from app.services.service_order_service import get_service_order
from app.services.repair_item_service import get_repair_items
from app.services.repair_technical_service import (
    save_technical_operation,
    PRICING_DIRECT_COST,
    PRICING_FIXED_PROFIT,
    PRICING_PERCENTAGE_PROFIT,
    PRICING_PERCENTAGE_SALE,
    get_technical_pricing_config,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


class RepairTechnicalPOSDialog(GlassDialog):
    """POS Técnico: costos reales, piezas, técnico y resultado de la reparación."""

    def __init__(self, order_id: int, checkout_result: dict, parent=None, user=None):
        super().__init__(parent, "POS Técnico")
        self.order_id = order_id
        self.user = user or getattr(parent, "user", None) or {}
        self.checkout_result = checkout_result or {}
        self.order = get_service_order(order_id)

        if self.order is None:
            raise ValueError("No se encontró el expediente de la reparación.")

        # El POS Técnico solo se abre desde flujos que ya validaron el
        # cierre comercial: Continuar desde POS Reparación o pendientes de Corte.
        # No volvemos a bloquear por el estado visual del expediente aquí,
        # porque el cierre comercial y el cierre técnico son operaciones distintas.

        # El POS Reparación transmite la elección de esta misma operación.
        # Los POS Técnicos abiertos desde Corte siguen usando el estado guardado.
        self.customer_provided_piece = bool(
            self.checkout_result.get("customer_provided_piece", False)
        )
        if not self.customer_provided_piece:
            connection = get_connection()
            try:
                order_columns = {
                    column[1]
                    for column in connection.execute(
                        "PRAGMA table_info(service_orders)"
                    ).fetchall()
                }
                if "customer_provided_piece" in order_columns:
                    piece_row = connection.execute(
                        "SELECT customer_provided_piece FROM service_orders WHERE id = ?",
                        (order_id,),
                    ).fetchone()
                    self.customer_provided_piece = bool(piece_row and piece_row[0])
            finally:
                connection.close()

        self.inventory = get_inventory_items()
        self.repair_items = get_repair_items(order_id)
        if not self.repair_items:
            raise ValueError("El expediente no tiene reparaciones registradas.")
        self.part_rows = []
        self.cost_rows = []

        self.setWindowTitle("POS Técnico")
        self.setModal(True)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.resize(980, 760)
        self.setMinimumSize(860, 680)

        self._apply_style()
        self._build_ui()
        if not self.customer_provided_piece and has_permission(self.user, "technical_pos.parts.manage"):
            self._add_part_row()
        if self.part_rows:
            # Muchos lectores de código de barras escriben como teclado:
            # dejamos listo el buscador al abrir el POS Técnico.
            QTimer.singleShot(0, self.part_rows[0]._search.setFocus)

    def _apply_style(self):
        self.setStyleSheet("""
            QLabel#Title { color:#211A2A; font-size:25px; font-weight:700; }
            QLabel#Subtitle { color:#756A85; font-size:12px; }
            QLabel#SectionTitle { color:#2A2233; font-size:15px; font-weight:700; }
            QLabel#SectionHint { color:#82778F; font-size:11px; }
            QLabel#ContextValue { color:#5E437F; font-size:13px; font-weight:700; }
            QLabel#Metric { color:#6C4AB6; font-size:23px; font-weight:900; }
            QLabel#Result { color:#5E437F; font-size:25px; font-weight:900; }
            QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                background:rgba(255,255,255,210);
                color:#2A2233;
                border:1px solid rgba(220,207,234,225);
                border-radius:11px;
                padding:6px 9px;
                min-height:34px;
                font-size:12px;
            }
            QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus {
                border:1px solid #9568C9;
                background:#FFFFFF;
            }
            QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled,
            QDoubleSpinBox:disabled {
                color:#9A90A2;
                background:rgba(245,242,248,150);
            }
            QCheckBox { color:#5E5367; font-size:12px; font-weight:700; spacing:7px; }
            QCheckBox::indicator {
                width:18px; height:18px; border-radius:6px;
                border:1px solid #B99BDD; background:rgba(255,255,255,180);
            }
            QCheckBox::indicator:checked {
                background:#8B58C7; border:1px solid #7F55B7;
            }
        """)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 16)
        root.setSpacing(10)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("POS Técnico")
        title.setObjectName("Title")
        subtitle = QLabel(
            "Resumen interno del taller. Esta información no aparece en el ticket del cliente."
        )
        subtitle.setObjectName("Subtitle")
        subtitle.setWordWrap(True)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()
        folio = QLabel(self.order.folio)
        folio.setStyleSheet("color:#8066A4;font-size:12px;font-weight:700;")
        header.addWidget(folio)
        root.addLayout(header)

        context = GlassCard(radius=18, shadow=False, tint="clear")
        cl = QHBoxLayout(context)
        cl.setContentsMargins(14, 9, 14, 9)
        self._context_item(cl, "SERVICIO", self._service_context(), 2)
        self._context_item(cl, "VENTA", "$ {:,.2f} {}".format(
            float(self.order.price or 0), self.order.currency_code
        ), 1)
        self._context_item(cl, "COBRO", "Confirmado", 1)
        root.addWidget(context)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 8, 0)
        body_layout.setSpacing(10)

        self.details_toggle = GlassButton(
            "⌄ Detalles del expediente y técnico",
            variant=GlassButton.SECONDARY,
        )
        self.details_toggle.setMinimumHeight(38)
        self.details_toggle.clicked.connect(self._toggle_details)
        body_layout.addWidget(self.details_toggle)

        self.details_host = QWidget()
        details_layout = QVBoxLayout(self.details_host)
        details_layout.setContentsMargins(0, 0, 0, 0)
        details_layout.setSpacing(10)
        details_layout.addWidget(self._build_repairs_card())
        details_layout.addWidget(self._build_technician_card())
        self.details_host.hide()
        body_layout.addWidget(self.details_host)

        body_layout.addWidget(self._build_parts_card())
        body_layout.addWidget(self._build_calculation_card())
        body_layout.addStretch()

        scroll.setWidget(body)
        root.addWidget(scroll, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        cancel.setMinimumWidth(110)
        cancel.clicked.connect(self.reject)

        finish = GlassButton("Finalizar reparación", variant=GlassButton.PRIMARY)
        finish.setMinimumWidth(170)
        finish.setEnabled(all(has_permission(self.user, key) for key in (
            "technical_pos.finalize", "technical_pos.parts.manage",
            "technical_pos.costs.manage", "technical_pos.technician.assign",
        )))
        finish.clicked.connect(self._finalize)

        footer.addWidget(cancel)
        footer.addWidget(finish)
        root.addLayout(footer)

    def _toggle_details(self):
        expanded = not self.details_host.isVisible()
        self.details_host.setVisible(expanded)
        self.details_toggle.setText(
            "⌃ Ocultar detalles del expediente y técnico"
            if expanded else "⌄ Detalles del expediente y técnico"
        )

    def _context_item(self, layout, caption, value, stretch=1):
        box = QVBoxLayout()
        box.setSpacing(1)
        c = QLabel(caption)
        c.setObjectName("SectionHint")
        v = QLabel(value)
        v.setObjectName("ContextValue")
        v.setWordWrap(True)
        box.addWidget(c)
        box.addWidget(v)
        layout.addLayout(box, stretch)

    def _service_context(self):
        repair = get_repair_type(self.order.repair_type_id) if self.order.repair_type_id else None
        if repair is None:
            return self.order.failure_description or "Reparación"
        text = repair.name
        if self.order.repair_variant_id:
            variant = next(
                (x for x in repair.variants if x.id == self.order.repair_variant_id),
                None,
            )
            if variant:
                text += " · " + variant.name
        return text

    def _build_repairs_card(self):
        card = GlassCard(radius=20, shadow=True, tint="clear")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(7)

        title = QLabel("REPARACIONES DEL EXPEDIENTE")
        title.setObjectName("SectionTitle")
        hint = QLabel(
            "Cada reparación conserva su precio, piezas, costos y resultado. El total corresponde al expediente completo."
        )
        hint.setObjectName("SectionHint")
        hint.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(hint)

        self.repair_summary_container = QVBoxLayout()
        self.repair_summary_container.setSpacing(5)
        layout.addLayout(self.repair_summary_container)
        self._refresh_repair_summary()
        return card

    def _refresh_repair_summary(self):
        if not hasattr(self, "repair_summary_container"):
            return

        while self.repair_summary_container.count():
            item = self.repair_summary_container.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        for repair in self.repair_items:
            row = QHBoxLayout()
            position = QLabel("#{}".format(repair["position"]))
            position.setObjectName("SectionHint")
            description = QLabel(repair["description"] or "Reparación")
            description.setObjectName("ContextValue")
            sale = QLabel("$ {:,.2f}".format(repair["sale_amount"]))
            sale.setObjectName("ContextValue")
            row.addWidget(position)
            row.addWidget(description, 1)
            row.addWidget(sale)
            wrapper = QWidget()
            wrapper.setLayout(row)
            self.repair_summary_container.addWidget(wrapper)

        total = sum(item["sale_amount"] for item in self.repair_items)
        total_label = QLabel(
            "TOTAL EXPEDIENTE  ·  $ {:,.2f} {}".format(
                total, self.order.currency_code
            )
        )
        total_label.setStyleSheet(
            "color:#6C4AB6;font-size:13px;font-weight:800;padding-top:3px;"
        )
        self.repair_summary_container.addWidget(total_label)

    def _repair_options(self):
        return [
            (
                "#{position} · {description}".format(
                    position=item["position"],
                    description=item["description"] or "Reparación",
                ),
                item["id"],
            )
            for item in self.repair_items
        ]

    def _fill_repair_combo(self, combo):
        combo.clear()
        for label, item_id in self._repair_options():
            combo.addItem(label, item_id)

    def _build_technician_card(self):
        card = GlassCard(radius=20, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(7)

        title = QLabel("RESPONSABLE TÉCNICO")
        title.setObjectName("SectionTitle")
        hint = QLabel(
            "Por defecto es el usuario que registra. Recepción puede seleccionar un técnico registrado."
        )
        hint.setObjectName("SectionHint")
        hint.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(hint)

        self.technician_combo = GlassComboBox()
        current_id = (self.user or {}).get("id")
        rows = self._technician_users()
        seen = set()

        for uid, username, role in rows:
            if uid in seen:
                continue
            seen.add(uid)
            self.technician_combo.addItem(
                "{}{}".format(
                    username,
                    " · usuario actual" if uid == current_id else "",
                ),
                uid,
            )

        if current_id is not None:
            index = self.technician_combo.findData(current_id)
            if index >= 0:
                self.technician_combo.setCurrentIndex(index)

        layout.addWidget(self.technician_combo)
        return card

    def _technician_users(self):
        current_id = (self.user or {}).get("id")
        connection = get_connection()
        try:
            rows = connection.execute(
                """
                SELECT id, username, role
                FROM users
                WHERE active = 1
                  AND (UPPER(role) IN ('TECNICO', 'TECHNICIAN') OR id = ?)
                ORDER BY username COLLATE NOCASE
                """,
                (current_id,),
            ).fetchall()
            return rows
        finally:
            connection.close()

    def _build_parts_card(self):
        card = GlassCard(radius=20, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(7)

        head = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel(
            "PIEZA PROPORCIONADA POR EL CLIENTE"
            if self.customer_provided_piece else "PIEZAS Y MATERIALES"
        )
        title.setObjectName("SectionTitle")
        hint = QLabel(
            "La pieza la proporciona el cliente. No se registra como costo ni se descuenta del inventario."
            if self.customer_provided_piece
            else "Busca por código de barras, código de pieza, nombre o categoría. "
                 "El costo se carga automáticamente desde el inventario."
        )
        hint.setObjectName("SectionHint")
        hint.setWordWrap(True)
        title_box.addWidget(title)
        title_box.addWidget(hint)
        head.addLayout(title_box)
        head.addStretch()
        if not self.customer_provided_piece:
            add = GlassButton("+ Agregar pieza", variant=GlassButton.SECONDARY)
            add.setMinimumWidth(125)
            add.clicked.connect(self._add_part_row)
            add.setEnabled(has_permission(self.user, "technical_pos.parts.manage"))
            head.addWidget(add)
        layout.addLayout(head)

        self.parts_container = QVBoxLayout()
        self.parts_container.setSpacing(7)
        if self.customer_provided_piece:
            customer_note = QLabel(
                "Pieza proporcionada por el cliente\n"
                "La garantía del taller, si aplica, corresponde únicamente a la mano de obra. "
                "El cliente asume la responsabilidad por defectos de fábrica de la pieza."
            )
            customer_note.setWordWrap(True)
            customer_note.setStyleSheet(
                "color:#6A4A2F;background:rgba(255,244,225,180);"
                "border:1px solid rgba(222,183,125,180);border-radius:10px;padding:10px;"
            )
            layout.addWidget(customer_note)
        else:
            layout.addLayout(self.parts_container)
        return card

    def _build_costs_card(self):
        card = GlassCard(radius=20, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(7)

        head = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("GANANCIA POR MANO DE OBRA Y GASTOS")
        title.setObjectName("SectionTitle")
        hint = QLabel(
            "Registra cuánto ganas por la mano de obra. Agrega únicamente gastos extra, "
            "como envío o consumibles. La mano de obra no se resta de la ganancia."
        )
        hint.setObjectName("SectionHint")
        hint.setWordWrap(True)
        title_box.addWidget(title)
        title_box.addWidget(hint)
        head.addLayout(title_box)
        head.addStretch()

        add = GlassButton("+ Agregar costo", variant=GlassButton.SECONDARY)
        add.setMinimumWidth(120)
        add.clicked.connect(lambda: self._add_cost_row())
        add.setEnabled(has_permission(self.user, "technical_pos.costs.manage"))
        head.addWidget(add)
        layout.addLayout(head)

        self.costs_container = QVBoxLayout()
        self.costs_container.setSpacing(7)
        layout.addLayout(self.costs_container)
        return card

    def _build_calculation_card(self):
        card = GlassCard(radius=20, shadow=True, tint="purple")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(8)

        title = QLabel("RESUMEN DE GANANCIA")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)

        self.pricing_method, self.pricing_value = get_technical_pricing_config()

        rule = QLabel("")
        rule.setObjectName("SectionHint")
        rule.setWordWrap(True)
        self.pricing_rule_label = rule
        # La regla interna se conserva en el registro técnico, pero no se muestra al cajero.
        rule.hide()

        metrics = QHBoxLayout()
        if self.customer_provided_piece:
            # Si la pieza es del cliente, el POS Técnico no debe mostrar
            # métricas ni captura de piezas: el importe cobrado se registra
            # como ganancia del taller/mano de obra.
            self.cost_metric = QLabel("$ 0.00")
            self.sale_metric = QLabel("$ 0.00")
            self.cost_metric.hide()
            self.sale_metric.hide()
            self.result_metric = self._metric(metrics, "GANANCIA")
        else:
            self.cost_metric = self._metric(metrics, "COSTO DE PIEZAS")
            self.sale_metric = self._metric(metrics, "TOTAL COBRADO")
            self.result_metric = self._metric(metrics, "GANANCIA")
        layout.addLayout(metrics)

        self.calculated_hint = QLabel(
            "Pieza proporcionada por el cliente: no se registra costo de pieza ni se descuenta inventario. "
            "El total cobrado se registra como ganancia del taller."
            if self.customer_provided_piece
            else "La ganancia se calcula restando al total cobrado únicamente el costo de las piezas utilizadas. "
                 "Los consumibles habituales no se registran por separado."
        )
        self.calculated_hint.setObjectName("SectionHint")
        self.calculated_hint.setWordWrap(True)
        layout.addWidget(self.calculated_hint)

        notes_title = QLabel("NOTA INTERNA (OPCIONAL)")
        notes_title.setObjectName("SectionHint")
        notes_title.setStyleSheet("font-weight:700;")
        layout.addWidget(notes_title)

        self.notes_input = QLineEdit()
        self.notes_input.setPlaceholderText(
            "Ej. pieza reutilizada, detalle técnico o incidencia"
        )
        self.notes_input.setMaxLength(500)
        self.notes_input.setToolTip(
            "Nota interna del taller. No se muestra al cliente."
        )
        layout.addWidget(self.notes_input)

        self._refresh_totals()
        return card

    def _metric(self, layout, caption):
        box = QVBoxLayout()
        label = QLabel(caption)
        label.setObjectName("SectionHint")
        value = QLabel("$ 0.00")
        value.setObjectName("Metric")
        box.addWidget(label)
        box.addWidget(value)
        layout.addLayout(box, 1)
        return value

    def _add_part_row(self):
        if not has_permission(self.user, "technical_pos.parts.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para agregar piezas a la reparación.")
            return
        can_use_inventory = has_permission(self.user, "technical_pos.inventory.use")
        can_use_supplier = has_permission(self.user, "technical_pos.supplier.use")
        if not can_use_inventory and not can_use_supplier:
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para seleccionar un origen de pieza.")
            return
        default_source = "INVENTORY" if can_use_inventory else "SUPPLIER"
        row = QWidget()
        row_layout = QVBoxLayout(row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(7)

        header = QHBoxLayout()
        source_inventory = GlassButton("Inventario", variant=GlassButton.PRIMARY)
        source_inventory.setEnabled(has_permission(self.user, "technical_pos.inventory.use"))
        source_supplier = GlassButton("Pieza de proveedor", variant=GlassButton.SECONDARY)
        source_supplier.setEnabled(has_permission(self.user, "technical_pos.supplier.use"))
        for source_button in (source_inventory, source_supplier):
            source_button.setCheckable(True)
            source_button.setAutoExclusive(True)
            source_button.setMinimumWidth(130)
        source_inventory.setChecked(default_source == "INVENTORY")
        source_supplier.setChecked(default_source == "SUPPLIER")
        header.addWidget(source_inventory, 2)
        header.addWidget(source_supplier, 2)

        qty_label = QLabel("Cantidad")
        qty = QSpinBox()
        qty.setRange(1, 999)
        qty.setValue(1)
        qty.setToolTip("Cantidad de piezas utilizadas")
        qty.valueChanged.connect(lambda _=0: self._refresh_totals())
        header.addWidget(qty_label)
        header.addWidget(qty)

        cost_box = QVBoxLayout()
        cost_label = QLabel("Costo por pieza")
        cost_label.setObjectName("SectionHint")
        cost = QDoubleSpinBox()
        cost.setRange(0, 100000000)
        cost.setDecimals(2)
        cost.setPrefix("$ ")
        cost.setValue(0)
        cost.setToolTip("Costo que pagó el taller por cada pieza")
        cost.valueChanged.connect(lambda _=0: self._refresh_totals())
        cost_box.addWidget(cost_label)
        cost_box.addWidget(cost)
        header.addLayout(cost_box)

        remove = GlassButton("×", variant=GlassButton.SECONDARY)
        remove.setMinimumWidth(34)
        remove.setToolTip("Quitar esta pieza")
        remove.clicked.connect(lambda _=False, r=row: self._remove_part_row(r))
        header.addWidget(remove)
        row_layout.addLayout(header)

        # Un solo espacio de contenido: cambia de página dentro de la misma fila,
        # sin abrir ventanas ni dejar paneles paralelos ocultos.
        body = QVBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        mode_stack = QStackedWidget()
        mode_stack.setObjectName("PartSourceStack")
        mode_stack.setStyleSheet(
            "QStackedWidget#PartSourceStack { background:transparent; border:none; }"
        )
        body.addWidget(mode_stack)
        row_layout.addLayout(body)

        inventory_page = QWidget()
        inventory_page_layout = QHBoxLayout(inventory_page)
        inventory_page_layout.setContentsMargins(0, 0, 0, 0)
        inventory_page_layout.setSpacing(10)

        inventory_panel = QWidget()
        inventory_layout = QVBoxLayout(inventory_panel)
        inventory_layout.setContentsMargins(0, 0, 0, 0)
        inventory_layout.setSpacing(5)
        search = QLineEdit()
        search.setPlaceholderText("Escanea o escribe código, nombre o categoría")
        search.setClearButtonEnabled(True)
        search.setToolTip("Puedes escanear el código de barras directamente aquí.")
        search.textChanged.connect(lambda _text, r=row: self._refresh_part_search(r))
        search.returnPressed.connect(lambda r=row: self._select_first_matching_inventory(r))
        inventory_layout.addWidget(search)

        results = QListWidget()
        results.setObjectName("InventorySearchResults")
        results.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        results.setUniformItemSizes(True)
        results.setMaximumHeight(5 * 34 + 8)
        results.setMinimumHeight(5 * 30)
        results.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        results.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        results.setStyleSheet(
            "QListWidget#InventorySearchResults { background:rgba(255,255,255,175); "
            "border:1px solid rgba(220,207,234,225); border-radius:10px; "
            "padding:3px; color:#2A2233; }"
            "QListWidget#InventorySearchResults::item { padding:6px; border-radius:6px; }"
            "QListWidget#InventorySearchResults::item:selected { "
            "background:#EDE2FA; color:#4C2D70; }"
        )
        results.currentItemChanged.connect(
            lambda current, _previous, r=row: self._inventory_selection_changed(r, current)
        )
        inventory_layout.addWidget(results)
        inventory_page_layout.addWidget(inventory_panel, 3)

        details = QFrame()
        details.setObjectName("SelectedPieceDetails")
        details.setStyleSheet(
            "QFrame#SelectedPieceDetails { background:rgba(246,241,252,170); "
            "border:1px solid rgba(202,180,228,190); border-radius:12px; }"
            "QLabel { background:transparent; border:none; }"
        )
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(12, 10, 12, 10)
        details_layout.setSpacing(5)
        details_heading = QLabel("PIEZA SELECCIONADA")
        details_heading.setObjectName("SectionHint")
        details_heading.setStyleSheet("font-weight:700;")
        selected_name = QLabel("Busca y selecciona una pieza")
        selected_name.setWordWrap(True)
        selected_name.setStyleSheet("color:#352644;font-size:13px;font-weight:700;")
        selected_stock = QLabel("")
        selected_stock.setObjectName("SectionHint")
        selected_cost = QLabel("")
        selected_cost.setStyleSheet("color:#6C4AB6;font-size:17px;font-weight:800;")
        details_layout.addWidget(details_heading)
        details_layout.addWidget(selected_name)
        details_layout.addWidget(selected_stock)
        details_layout.addWidget(selected_cost)
        details_layout.addStretch()
        inventory_page_layout.addWidget(details, 2)
        mode_stack.addWidget(inventory_page)

        supplier_panel = QWidget()
        supplier_layout = QVBoxLayout(supplier_panel)
        supplier_layout.setContentsMargins(0, 0, 0, 0)
        supplier_layout.setSpacing(7)
        name = QLineEdit()
        name.setPlaceholderText("Nombre de la pieza que se va a pedir")
        provider = QLineEdit()
        provider.setPlaceholderText("Nombre del proveedor")
        supplier_layout.addWidget(name)
        supplier_layout.addWidget(provider)
        supplier_note = QLabel(
            "Captura el costo que pagará el taller. Esta pieza no se descuenta del inventario."
        )
        supplier_note.setObjectName("SectionHint")
        supplier_note.setWordWrap(True)
        supplier_layout.addWidget(supplier_note)
        supplier_layout.addStretch()
        mode_stack.addWidget(supplier_panel)

        row._mode_stack = mode_stack
        row._inventory_page = inventory_page
        row._source_inventory = source_inventory
        row._source_supplier = source_supplier
        row._source_type = default_source
        row._search = search
        row._results = results
        row._inventory_panel = inventory_panel
        row._details_panel = details
        row._selected_name = selected_name
        row._selected_stock = selected_stock
        row._selected_cost = selected_cost
        row._supplier_panel = supplier_panel
        row._name = name
        row._provider = provider
        row._qty = qty
        row._cost = cost
        row._repair_item_id = self.repair_items[0]["id"] if self.repair_items else None
        row._last_source = default_source

        source_inventory.clicked.connect(lambda _checked=False, r=row: self._set_part_source(r, "INVENTORY"))
        source_supplier.clicked.connect(lambda _checked=False, r=row: self._set_part_source(r, "SUPPLIER"))
        self.part_rows.append(row)
        self.parts_container.addWidget(row)
        self._refresh_part_search(row)
        self._set_part_source(row, default_source)
        self._refresh_totals()

    def _refresh_part_search(self, row):
        query = row._search.text().strip().casefold()
        current_id = (
            row._results.currentItem().data(Qt.ItemDataRole.UserRole)
            if row._results.currentItem() else None
        )
        row._results.blockSignals(True)
        row._results.clear()
        matches = []
        for inv in self.inventory:
            haystack = " ".join(
                str(value or "") for value in (
                    inv.sku, inv.name, inv.category, inv.description
                )
            ).casefold()
            if query and query not in haystack:
                continue
            matches.append(inv)

        exact_sku = next(
            (inv for inv in matches if query and inv.sku.casefold() == query),
            None,
        )
        for inv in matches:
            stock = int(inv.stock) if float(inv.stock).is_integer() else inv.stock
            label = "{}  ·  {} pzas".format(inv.name, stock)
            if inv.sku:
                label = "{}  |  {}".format(inv.sku, label)
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, inv.id)
            item.setToolTip(
                "{}\nCategoría: {}\nCódigo: {}\nExistencia: {}\nCosto: $ {:,.2f}".format(
                    inv.name, inv.category or "General", inv.sku or "Sin código",
                    stock, float(inv.unit_cost or 0),
                )
            )
            row._results.addItem(item)

        selected_index = -1
        wanted_id = exact_sku.id if exact_sku else current_id
        if wanted_id is not None:
            for i in range(row._results.count()):
                if row._results.item(i).data(Qt.ItemDataRole.UserRole) == wanted_id:
                    selected_index = i
                    break
        if selected_index < 0 and row._results.count() == 1:
            selected_index = 0
        if selected_index >= 0:
            row._results.setCurrentRow(selected_index)
        row._results.blockSignals(False)
        self._inventory_selection_changed(row, row._results.currentItem())
        self._refresh_totals()

    def _select_first_matching_inventory(self, row):
        current = row._results.currentItem()
        if current is None and row._results.count():
            row._results.setCurrentRow(0)
            current = row._results.currentItem()
        if current is not None:
            self._inventory_selection_changed(row, current)

    def _inventory_selection_changed(self, row, item):
        if item is None:
            if row._results.count():
                row._selected_name.setText("Selecciona una pieza")
                row._selected_stock.setText(
                    "Elige un resultado de la lista para cargar su costo."
                )
            else:
                row._selected_name.setText("No hay piezas que coincidan")
                row._selected_stock.setText(
                    "Prueba con otro código, nombre o categoría."
                )
            row._selected_cost.setText("")
            row._cost.setValue(0)
            return
        item_id = item.data(Qt.ItemDataRole.UserRole)
        inv = next((entry for entry in self.inventory if entry.id == item_id), None)
        if inv is None:
            return
        stock = int(inv.stock) if float(inv.stock).is_integer() else inv.stock
        row._selected_name.setText(inv.name)
        row._selected_stock.setText(
            "Categoría: {}\nExistencia: {} pzas\nCódigo: {}".format(
                inv.category or "General", stock, inv.sku or "Sin código"
            )
        )
        row._selected_cost.setText("Costo: $ {:,.2f}".format(float(inv.unit_cost or 0)))
        row._cost.blockSignals(True)
        row._cost.setValue(float(inv.unit_cost or 0))
        row._cost.blockSignals(False)
        self._refresh_totals()

    def _set_part_source(self, row, source_type):
        permission_key = "technical_pos.supplier.use" if source_type == "SUPPLIER" else "technical_pos.inventory.use"
        if not has_permission(self.user, permission_key):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para elegir ese origen de pieza.")
            return
        row._source_type = source_type
        row._source_inventory.setChecked(source_type == "INVENTORY")
        row._source_supplier.setChecked(source_type == "SUPPLIER")
        row._source_inventory.set_variant(
            GlassButton.PRIMARY if source_type == "INVENTORY" else GlassButton.SECONDARY
        )
        row._source_supplier.set_variant(
            GlassButton.PRIMARY if source_type == "SUPPLIER" else GlassButton.SECONDARY
        )
        self._refresh_part_row(row)

    def _refresh_part_row(self, row):
        source_type = row._source_type
        inventory_source = source_type == "INVENTORY"
        if source_type != row._last_source:
            if source_type == "SUPPLIER":
                row._name.clear()
                row._provider.clear()
                row._cost.setValue(0)
            row._last_source = source_type
        # Ambas opciones ocupan exactamente el mismo espacio visual.
        # Solo cambia la página activa del panel, nunca se crea una ventana.
        row._mode_stack.setCurrentWidget(
            row._inventory_page if inventory_source else row._supplier_panel
        )
        row._cost.setEnabled(not inventory_source)
        if inventory_source:
            self._inventory_selection_changed(row, row._results.currentItem())
        self._refresh_totals()

    def _remove_part_row(self, row):
        if len(self.part_rows) <= 1:
            self._set_part_source(row, "INVENTORY")
            row._search.clear()
            row._name.clear()
            row._provider.clear()
            row._qty.setValue(1)
            row._cost.setValue(0)
            return
        self.part_rows.remove(row)
        row.setParent(None)
        row.deleteLater()
        self._refresh_totals()

    def _add_cost_row(self, default_label=""):
        if not has_permission(self.user, "technical_pos.costs.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para agregar costos o conceptos de mano de obra.")
            return
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        repair_combo = GlassComboBox()
        self._fill_repair_combo(repair_combo)
        layout.addWidget(repair_combo, 2)

        label = QLineEdit()
        label.setPlaceholderText("Concepto del gasto, por ejemplo: Envío")
        label.setText(default_label)
        amount = QDoubleSpinBox()
        amount.setRange(0, 100000000)
        amount.setDecimals(2)
        amount.setPrefix("$ ")
        amount.valueChanged.connect(lambda _=0: self._refresh_totals())
        remove = GlassButton("×", variant=GlassButton.SECONDARY)
        remove.setMinimumWidth(34)
        remove.clicked.connect(lambda _=False, r=row: self._remove_cost_row(r))

        layout.addWidget(label, 1)
        layout.addWidget(amount, 1)
        layout.addWidget(remove)

        row._repair = repair_combo
        row._label = label
        row._amount = amount
        row._concept_type = "LABOR" if default_label else "OTHER"
        self.cost_rows.append(row)
        self.costs_container.addWidget(row)
        self._refresh_totals()

    def _remove_cost_row(self, row):
        if len(self.cost_rows) <= 1:
            row._label.clear()
            row._amount.setValue(0)
            return
        self.cost_rows.remove(row)
        row.setParent(None)
        row.deleteLater()
        self._refresh_totals()

    def _collect_parts(self):
        usages = []
        for row in self.part_rows:
            source = row._source_type
            qty = int(row._qty.value())
            if source == "INVENTORY":
                item = row._results.currentItem()
                item_id = item.data(Qt.ItemDataRole.UserRole) if item else None
                if item_id is None:
                    raise ValueError("Busca y selecciona una pieza del inventario.")
                inv = next((x for x in self.inventory if x.id == item_id), None)
                if inv is None:
                    raise ValueError("La pieza seleccionada ya no existe en el inventario.")
                usages.append({
                    "source_type": "INVENTORY",
                    "inventory_item_id": int(item_id),
                    "quantity": qty,
                    "provider_name": "",
                    "piece_name": inv.name,
                    "unit_cost": float(inv.unit_cost),
                    "repair_item_id": row._repair_item_id,
                    "usage_type": "PART",
                })
            else:
                name = row._name.text().strip()
                provider = row._provider.text().strip()
                cost = float(row._cost.value())
                if not name:
                    raise ValueError("Escribe el nombre de la pieza que se va a pedir.")
                if not provider:
                    raise ValueError("Escribe el nombre del proveedor.")
                if cost <= 0:
                    raise ValueError("Captura el costo de la pieza del proveedor.")
                usages.append({
                    "source_type": "SUPPLIER",
                    "inventory_item_id": None,
                    "quantity": qty,
                    "provider_name": provider,
                    "piece_name": name,
                    "unit_cost": cost,
                    "repair_item_id": row._repair_item_id,
                })
        return usages

    def _collect_costs(self):
        # El POS Técnico no pide capturar consumibles ni gastos cotidianos.
        # Solo se registran piezas reales mediante _collect_parts().
        return []

    def _direct_cost_preview(self):
        part_cost = 0.0
        for row in self.part_rows:
            qty = row._qty.value()
            part_cost += qty * row._cost.value()
        # Consumibles habituales están incluidos en el precio del trabajo.
        return round(part_cost, 2)

    def _sale_amount(self):
        operation_id = (self.checkout_result or {}).get("financial_operation_id")
        if operation_id is not None:
            connection = get_connection()
            try:
                row = connection.execute(
                    "SELECT total FROM financial_operations WHERE id = ?",
                    (operation_id,),
                ).fetchone()
                if row is not None:
                    return float(row[0] or 0)
            except Exception:
                # Si se abre desde Corte sin una operación comercial asociada,
                # se conserva el precio registrado en el expediente.
                pass
            finally:
                connection.close()
        return float(self.order.price or 0)

    def _refresh_totals(self):
        if not hasattr(self, "pricing_rule_label"):
            return

        costs = self._direct_cost_preview()
        sale = self._sale_amount()
        profit = sale - costs

        self.cost_metric.setText("$ {:,.2f}".format(costs))
        self.sale_metric.setText("$ {:,.2f}".format(sale))
        self.result_metric.setText("$ {:,.2f}".format(profit))
        self.calculated_hint.setText(
            "Total cobrado menos costo de las piezas utilizadas. "
            "Los consumibles habituales no se registran por separado."
        )

    def _finalize(self):
        if not has_permission(self.user, "technical_pos.finalize"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para finalizar la operación técnica.")
            return
        for permission_key, action_label in (
            ("technical_pos.parts.manage", "administrar piezas de reparación"),
            ("technical_pos.costs.manage", "modificar costos y mano de obra"),
            ("technical_pos.technician.assign", "asignar al técnico responsable"),
        ):
            if not has_permission(self.user, permission_key):
                GlassMessageBox.warning(self, "Acción no permitida", f"Tu rol no tiene permiso para {action_label}.")
                return

        evidence_count = get_service_order_evidence_count(self.order_id)
        if evidence_count == 0:
            from PySide6.QtWidgets import QMessageBox
            warning = QMessageBox(self)
            warning.setIcon(QMessageBox.Icon.Warning)
            warning.setWindowTitle("Falta evidencia final")
            warning.setText("Falta evidencia final. Se recomienda agregarla antes de cerrar.")
            warning.setInformativeText(
                "Puedes continuar sin evidencia. El expediente conservará la advertencia."
            )
            continue_button = warning.addButton(
                "Continuar sin evidencia",
                QMessageBox.ButtonRole.DestructiveRole,
            )
            warning.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
            warning.exec()
            if warning.clickedButton() is not continue_button:
                return

        try:
            parts = self._collect_parts()
            costs = self._collect_costs()
            technician_id = self.technician_combo.currentData()
            result = save_technical_operation(
                self.order_id,
                technician_user_id=technician_id,
                pricing_method=self.pricing_method,
                profit_value=self.pricing_value,
                costs=costs,
                notes=self.notes_input.text().strip(),
                created_by=(self.user or {}).get("id"),
                close=True,
                part_usages=parts,
            )
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo finalizar la reparación",
                str(exc),
            )
            return

        message = (
            "{} fue completada en POS Técnico.\n"
            "Costo de piezas: $ {:,.2f}\n"
            "Ganancia del técnico/taller: $ {:,.2f}\n\n"
            "La venta y la garantía ya estaban cerradas en POS Reparación."
        ).format(
            self.order.folio,
            result["direct_cost_total"],
            result["result_amount"],
        )
        GlassMessageBox.information(self, "POS Técnico completado", message)

        self.done(1)
