from PySide6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QComboBox, QSpinBox,
    QDoubleSpinBox, QCheckBox, QWidget, QScrollArea, QFrame
)
from PySide6.QtCore import Qt

from app.database.database import get_connection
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
        self._add_part_row()
        self._add_cost_row("Mano de obra")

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
            "Costos internos de la reparación. No se muestran al cliente."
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
        body_layout.addWidget(self._build_costs_card())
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
        title = QLabel("PIEZAS Y MATERIALES")
        title.setObjectName("SectionTitle")
        hint = QLabel(
            "Inventario compartido con POS Normal. Consumo y merma se descuentan únicamente al finalizar."
        )
        hint.setObjectName("SectionHint")
        title_box.addWidget(title)
        title_box.addWidget(hint)
        head.addLayout(title_box)
        head.addStretch()
        add = GlassButton("+ Agregar pieza", variant=GlassButton.SECONDARY)
        add.setMinimumWidth(125)
        add.clicked.connect(self._add_part_row)
        head.addWidget(add)
        layout.addLayout(head)

        self.parts_container = QVBoxLayout()
        self.parts_container.setSpacing(7)
        layout.addLayout(self.parts_container)
        return card

    def _build_costs_card(self):
        card = GlassCard(radius=20, shadow=True, tint="soft")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(7)

        head = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("MANO DE OBRA Y OTROS COSTOS")
        title.setObjectName("SectionTitle")
        hint = QLabel(
            "La mano de obra es ingreso del negocio. Aquí solo se registran además los costos directos reales de esta reparación."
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

        title = QLabel("CÁLCULO DE RESULTADO")
        title.setObjectName("SectionTitle")
        layout.addWidget(title)

        self.pricing_method, self.pricing_value = get_technical_pricing_config()

        rule = QLabel("")
        rule.setObjectName("SectionHint")
        rule.setWordWrap(True)
        self.pricing_rule_label = rule
        layout.addWidget(rule)

        metrics = QHBoxLayout()
        self.cost_metric = self._metric(metrics, "COSTO DIRECTO")
        self.sale_metric = self._metric(metrics, "VENTA")
        self.result_metric = self._metric(metrics, "RESULTADO")
        layout.addLayout(metrics)

        self.calculated_hint = QLabel("")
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
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        source = GlassComboBox()
        source.addItem("Inventario", "INVENTORY")
        source.addItem("Merma / daño", "SHRINKAGE")
        source.addItem("Pieza externa", "EXTERNAL")
        source.addItem("Pieza de proveedor", "SUPPLIER")
        source.currentIndexChanged.connect(
            lambda _=0, r=row: self._refresh_part_row(r)
        )
        layout.addWidget(source, 1)

        repair_combo = GlassComboBox()
        self._fill_repair_combo(repair_combo)
        repair_combo.currentIndexChanged.connect(
            lambda _=0, r=row: self._refresh_part_search(r)
        )
        layout.addWidget(repair_combo, 2)

        search = QLineEdit()
        search.setPlaceholderText("Buscar pieza por nombre / SKU")
        search.textChanged.connect(
            lambda _text, r=row: self._refresh_part_search(r)
        )
        layout.addWidget(search, 2)

        item = GlassComboBox()
        layout.addWidget(item, 2)

        name = QLineEdit()
        name.setPlaceholderText("Nombre de pieza externa")
        name.hide()
        layout.addWidget(name, 2)

        provider = QLineEdit()
        provider.setPlaceholderText("Proveedor")
        provider.hide()
        layout.addWidget(provider, 1)

        qty = QSpinBox()
        qty.setRange(1, 999)
        qty.setValue(1)
        qty.valueChanged.connect(lambda _=0: self._refresh_totals())
        layout.addWidget(qty)

        cost = QDoubleSpinBox()
        cost.setRange(0, 100000000)
        cost.setDecimals(2)
        cost.setPrefix("$ ")
        cost.setValue(0)
        cost.valueChanged.connect(lambda _=0: self._refresh_totals())
        layout.addWidget(cost)

        remove = GlassButton("×", variant=GlassButton.SECONDARY)
        remove.setMinimumWidth(34)
        remove.clicked.connect(lambda _=False, r=row: self._remove_part_row(r))
        layout.addWidget(remove)

        row._source = source
        row._repair = repair_combo
        row._search = search
        row._item = item
        row._name = name
        row._provider = provider
        row._qty = qty
        row._cost = cost

        self.part_rows.append(row)
        self.parts_container.addWidget(row)
        self._populate_inventory(row)
        self._refresh_part_row(row)
        self._refresh_totals()

    def _populate_inventory(self, row):
        row._item.clear()
        for inv in self.inventory:
            row._item.addItem(
                "[{}] {} · {} pzas".format(
                    inv.sku or "SIN SKU",
                    inv.name,
                    int(inv.stock) if inv.stock.is_integer() else inv.stock,
                ),
                inv.id,
            )

    def _repair_inventory_keywords(self, row=None):
        item_id = row._repair.currentData() if row is not None else self.repair_items[0]["id"]
        repair_item = next(
            (item for item in self.repair_items if item["id"] == item_id),
            self.repair_items[0],
        )
        repair = (
            get_repair_type(repair_item["repair_type_id"])
            if repair_item["repair_type_id"] else None
        )
        if repair is None:
            text = repair_item["description"] or ""
        else:
            text = "{} {}".format(repair.code or "", repair.name or "").upper()
            if repair_item["repair_variant_id"]:
                variant = next(
                    (x for x in repair.variants if x.id == repair_item["repair_variant_id"]),
                    None,
                )
                if variant:
                    text += " " + (variant.code or "") + " " + variant.name
        if any(x in text for x in ("PANTALL", "DISPLAY", "LCD", "OLED")):
            return ("PANTALL", "DISPLAY", "LCD", "OLED")

        if any(x in text for x in ("CENTRO_CARGA", "CENTRO DE CARGA", "CARGA")):
            # La variante de centro de carga restringe la búsqueda cuando existe.
            if "TIPO C" in text or "TYPE C" in text:
                return ("CARGA", "USB-C", "TYPE C", "TIPO C")
            if "V8" in text:
                return ("CARGA", "V8", "MICRO USB")
            if "PIN" in text:
                return ("CARGA", "PIN")
            if "PIEZA COMPLETA" in text or "COMPLETA" in text:
                return ("CENTRO", "CARGA", "COMPLETA")
            return ("CENTRO", "CARGA", "USB", "TYPE C", "TIPO C", "V8", "PIN")

        if any(x in text for x in ("BATER",)):
            return ("BATER",)

        if any(x in text for x in ("SOFTWARE", "SOFT")):
            return ("SOFTWARE", "SOFT")

        return ()

    def _refresh_part_search(self, row):
        if row._source.currentData() not in {"INVENTORY", "SHRINKAGE"}:
            return
        query = row._search.text().strip().upper()
        keywords = self._repair_inventory_keywords(row)
        current = row._item.currentData()

        row._item.blockSignals(True)
        row._item.clear()
        for inv in self.inventory:
            haystack = " ".join(
                str(x or "") for x in (inv.sku, inv.name, inv.category)
            ).upper()
            if keywords and not any(k in haystack for k in keywords):
                continue
            if query and query not in haystack:
                continue
            row._item.addItem(
                "{} · {} pzas".format(
                    inv.name,
                    int(inv.stock) if inv.stock.is_integer() else inv.stock,
                ),
                inv.id,
            )
        index = row._item.findData(current)
        if index >= 0:
            row._item.setCurrentIndex(index)
        row._item.blockSignals(False)
        self._refresh_totals()

    def _refresh_part_row(self, row):
        source_type = row._source.currentData()
        external = source_type in {"EXTERNAL", "SUPPLIER"}
        row._search.setVisible(not external)
        row._item.setVisible(not external)
        row._name.setVisible(external)
        row._provider.setVisible(external)

        if external:
            row._name.setPlaceholderText(
                "Nombre de pieza externa" if source_type == "EXTERNAL"
                else "Nombre de pieza de proveedor"
            )
            row._provider.setPlaceholderText("Proveedor")
            row._cost.setEnabled(True)
        else:
            selected = row._item.currentData()
            inv = next((x for x in self.inventory if x.id == selected), None)
            row._cost.setEnabled(False)
            row._cost.setValue(float(inv.unit_cost) if inv else 0)

        self._refresh_totals()

    def _remove_part_row(self, row):
        if len(self.part_rows) <= 1:
            row._source.setCurrentIndex(0)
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
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        repair_combo = GlassComboBox()
        self._fill_repair_combo(repair_combo)
        layout.addWidget(repair_combo, 2)

        label = QLineEdit()
        label.setPlaceholderText("Concepto, por ejemplo: Mano de obra")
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
            source = row._source.currentData()
            qty = int(row._qty.value())
            if source in {"INVENTORY", "SHRINKAGE"}:
                item_id = row._item.currentData()
                if item_id is None:
                    continue
                inv = next((x for x in self.inventory if x.id == item_id), None)
                if inv is None:
                    raise ValueError("Una pieza de inventario seleccionada ya no existe.")
                usages.append({
                    "source_type": "INVENTORY",
                    "inventory_item_id": int(item_id),
                    "quantity": qty,
                    "provider_name": "",
                    "piece_name": inv.name,
                    "unit_cost": float(inv.unit_cost),
                    "repair_item_id": row._repair.currentData(),
                    "usage_type": "SHRINKAGE" if source == "SHRINKAGE" else "PART",
                })
            else:
                name = row._name.text().strip()
                provider = row._provider.text().strip()
                cost = float(row._cost.value())
                if not name:
                    raise ValueError("La pieza externa requiere nombre.")
                if not provider:
                    raise ValueError("La pieza externa requiere proveedor.")
                usages.append({
                    "source_type": source,
                    "inventory_item_id": None,
                    "quantity": qty,
                    "provider_name": provider,
                    "piece_name": name,
                    "unit_cost": cost,
                    "repair_item_id": row._repair.currentData(),
                })
        return usages

    def _collect_costs(self):
        costs = []
        for row in self.cost_rows:
            label = row._label.text().strip()
            amount = float(row._amount.value())
            if not label and amount <= 0:
                continue
            if not label:
                raise ValueError("Cada costo directo requiere un concepto.")
            costs.append({
                "concept_type": row._concept_type,
                "label": label,
                "amount": amount,
                "repair_item_id": row._repair.currentData(),
            })
        return costs

    def _direct_cost_preview(self):
        part_cost = 0.0
        for row in self.part_rows:
            qty = row._qty.value()
            part_cost += qty * row._cost.value()
        cost_total = sum(
            row._amount.value()
            for row in self.cost_rows
            if row._label.text().strip().casefold() != "mano de obra"
        )
        return round(part_cost + cost_total, 2)

    def _refresh_totals(self):
        if not hasattr(self, "pricing_rule_label"):
            return

        direct = self._direct_cost_preview()
        sale = float(self.order.price or 0)
        method = self.pricing_method
        value = self.pricing_value

        self.cost_metric.setText("$ {:,.2f}".format(direct))
        self.sale_metric.setText("$ {:,.2f}".format(sale))
        result = sale - direct
        self.result_metric.setText("$ {:,.2f}".format(result))

        if method == PRICING_FIXED_PROFIT:
            self.pricing_rule_label.setText(
                "Regla configurada: costo + ganancia fija de $ {:,.2f}.".format(value)
            )
            suggested = direct + value
            self.calculated_hint.setText(
                "El sistema calcularía una venta de $ {:,.2f} con esa regla. "
                "El precio ya cobrado permanece histórico.".format(suggested)
            )
        elif method == PRICING_PERCENTAGE_PROFIT:
            self.pricing_rule_label.setText(
                "Regla configurada: costo + {}% de ganancia.".format(value)
            )
            suggested = direct * (1 + value / 100)
            self.calculated_hint.setText(
                "El sistema calcularía una venta de $ {:,.2f} con esa regla. "
                "El precio ya cobrado permanece histórico.".format(suggested)
            )
        elif method == PRICING_PERCENTAGE_SALE:
            self.pricing_rule_label.setText(
                "Regla configurada: {}% de margen sobre la venta.".format(value)
            )
            if value >= 100:
                suggested = 0
            else:
                suggested = direct / (1 - value / 100)
            self.calculated_hint.setText(
                "El sistema calcularía una venta de $ {:,.2f} con ese margen. "
                "El precio ya cobrado permanece histórico.".format(suggested)
            )
        else:
            self.pricing_rule_label.setText(
                "Regla configurada: costos directos y resultado real."
            )
            self.calculated_hint.setText(
                "Resultado real = venta - costos directos. Puede ser positivo o negativo."
            )

    def _finalize(self):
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
            "Costo directo: $ {:,.2f}\n"
            "Resultado real: $ {:,.2f}\n\n"
            "La venta y la garantía ya estaban cerradas en POS Reparación."
        ).format(
            self.order.folio,
            result["direct_cost_total"],
            result["result_amount"],
        )
        GlassMessageBox.information(self, "POS Técnico completado", message)

        self.done(1)
