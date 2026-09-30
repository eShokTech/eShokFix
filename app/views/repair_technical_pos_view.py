from PySide6.QtWidgets import (
    QVBoxLayout, QHBoxLayout, QLabel, QWidget, QCheckBox, QMessageBox
)
from PySide6.QtCore import Qt

from app.models.repair_pos import RepairPaymentLine
from app.services.repair_finalization_service import finalize_repair
from app.services.repair_type_service import get_repair_type
from app.services.inventory_service import (
    PART_EXTERNAL,
    PART_INVENTORY,
    PART_NONE,
    get_inventory_items,
)
from app.services.evidence_service import get_service_order_evidence_count
from app.services.service_order_service import get_service_order
from app.views.inventory_manager_dialog import InventoryManagerDialog
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


class RepairTechnicalPOSDialog(GlassDialog):
    """POS Técnico posterior al cobro financiero de la reparación."""

    def __init__(self, order_id: int, checkout_result: dict, parent=None, user=None):
        super().__init__(parent, "POS Técnico")
        self.order_id = order_id
        self.user = user or getattr(parent, "user", None)
        self.checkout_result = checkout_result
        self.order = get_service_order(order_id)

        if self.order is None or self.order.status != "LISTO":
            raise ValueError("POS Técnico solo puede abrirse con un expediente LISTO.")

        self.setWindowTitle("POS Técnico")
        self.setModal(True)
        self.setWindowModality(Qt.WindowModality.WindowModal)
        self.setMinimumSize(760, 560)

        self._apply_style()
        self._build_ui()
        self._refresh_piece_selector()

    def _apply_style(self):
        self.setStyleSheet("""
            QLabel#Title { color:#211A2A; font-size:25px; font-weight:700; }
            QLabel#Subtitle { color:#756A85; font-size:12px; }
            QLabel#SectionTitle { color:#2A2233; font-size:15px; font-weight:700; }
            QLabel#SectionHint { color:#82778F; font-size:11px; }
            QLabel#ContextValue { color:#5E437F; font-size:13px; font-weight:700; }
            QLabel#SummaryValue { color:#6C4AB6; font-size:28px; font-weight:900; }
            QLabel#TechnicalValue { color:#5E437F; font-size:18px; font-weight:800; }
            QCheckBox { color:#5E5367; font-size:12px; font-weight:700; spacing:7px; }
            QCheckBox::indicator { width:18px; height:18px; border-radius:6px;
                border:1px solid #B99BDD; background:rgba(255,255,255,180); }
            QCheckBox::indicator:checked { background:#8B58C7; border:1px solid #7F55B7; }
        """)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 18, 22, 16)
        root.setSpacing(12)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title = QLabel("POS Técnico")
        title.setObjectName("Title")
        subtitle = QLabel(
            "Define la operación técnica y la pieza que se instalará antes de entregar el equipo."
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
        cl.setContentsMargins(14, 10, 14, 10)

        self._context_item(cl, "SERVICIO", self.order.failure_description or "Reparación", 2)
        self._context_item(cl, "COBRO", self._payment_summary(), 1)
        root.addWidget(context)

        technical = GlassCard(radius=20, shadow=True, tint="soft")
        tl = QVBoxLayout(technical)
        tl.setContentsMargins(16, 14, 16, 14)
        tl.setSpacing(10)

        heading = QLabel("OPERACIÓN TÉCNICA")
        heading.setObjectName("SectionTitle")
        tl.addWidget(heading)

        self.context_label = QLabel("")
        self.context_label.setObjectName("SectionHint")
        self.context_label.setWordWrap(True)
        tl.addWidget(self.context_label)

        row = QHBoxLayout()
        row.setSpacing(8)

        self.piece_external = QCheckBox("Pieza externa")
        self.piece_external.setToolTip(
            "La pieza la proporciona el cliente. No se descuenta inventario ni genera garantía de pieza."
        )
        self.piece_external.toggled.connect(self._piece_external_changed)
        row.addWidget(self.piece_external)

        self.piece_selector = GlassComboBox()
        self.piece_selector.setPlaceholderText("Seleccionar pieza de inventario")
        self.piece_selector.setMinimumWidth(360)
        self.piece_selector.currentIndexChanged.connect(
            lambda _index: self._piece_selection_changed()
        )
        row.addWidget(self.piece_selector, 1)

        manage = GlassButton("Gestionar", variant=GlassButton.SECONDARY)
        manage.setMinimumWidth(92)
        manage.setAutoDefault(False)
        manage.clicked.connect(self._manage_inventory)
        row.addWidget(manage)
        tl.addLayout(row)

        self.piece_info = QLabel("")
        self.piece_info.setObjectName("SectionHint")
        self.piece_info.setWordWrap(True)
        tl.addWidget(self.piece_info)

        root.addWidget(technical, 1)

        summary = GlassCard(radius=18, shadow=True, tint="purple")
        sl = QHBoxLayout(summary)
        sl.setContentsMargins(14, 10, 14, 10)

        left = QVBoxLayout()
        label = QLabel("COBRO CONFIRMADO")
        label.setObjectName("SectionHint")
        value = QLabel(self._payment_summary())
        value.setObjectName("TechnicalValue")
        left.addWidget(label)
        left.addWidget(value)
        sl.addLayout(left, 1)

        self.ticket_check = QCheckBox("Imprimir ticket")
        self.ticket_check.setChecked(bool(self.checkout_result.get("print_ticket")))
        sl.addWidget(self.ticket_check)

        root.addWidget(summary)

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

    def _payment_summary(self):
        lines = self.checkout_result.get("payment_lines", [])
        if not lines:
            return "Pago previo"
        total = sum(float(line.received_amount) for line in lines)
        return "{} pago(s) · importe recibido registrado".format(len(lines))

    def _technical_inventory_keywords(self):
        repair = get_repair_type(self.order.repair_type_id) if self.order.repair_type_id else None
        if repair is None:
            return "Inventario técnico", ()

        text = "{} {}".format(
            repair.code or "",
            repair.name or "",
        ).upper()

        groups = [
            (("PANTALL", "DISPLAY", "LCD", "OLED"), "Pantallas",
             ("PANTALL", "DISPLAY", "LCD", "OLED")),
            (("CENTRO_CARGA", "CENTRO DE CARGA", "CARGA"), "Centro de carga",
             ("CARGA", "USB", "TYPE C", "TIPO C", "V8", "PIN")),
            (("BATER",), "Baterías", ("BATER",)),
            (("SOFTWARE", "SOFT"), "Software", ("SOFTWARE", "SOFT")),
        ]
        for needles, label, keywords in groups:
            if any(n in text for n in needles):
                return label, keywords
        return repair.name or "Inventario técnico", ()

    def _refresh_piece_selector(self):
        label, keywords = self._technical_inventory_keywords()
        self.context_label.setText(
            "Reparación seleccionada: {}. El inventario mostrado corresponde a esta operación."
            .format(label)
            if keywords else
            "Esta reparación aún no tiene una familia de inventario técnico configurada."
        )

        self.piece_selector.clear()
        self.piece_selector.addItem("Sin pieza de inventario", None)

        for item in get_inventory_items():
            haystack = " ".join(
                str(v or "") for v in (item.category, item.name, item.sku)
            ).upper()
            if keywords and not any(k in haystack for k in keywords):
                continue
            self.piece_selector.addItem(
                "{}{} · {} pzas".format(
                    "[{}] ".format(item.sku) if item.sku else "",
                    item.name,
                    int(item.stock) if item.stock.is_integer() else item.stock,
                ),
                item.id,
            )

        self.piece_info.setText(
            "{}: selecciona la pieza que se instalará.".format(label)
            if keywords else
            "Sin pieza de inventario registrada para esta reparación."
        )

    def _piece_external_changed(self, checked):
        self.piece_selector.setEnabled(not checked)
        if checked:
            self.piece_selector.setCurrentIndex(0)
            self.piece_info.setText(
                "Pieza externa: no se descuenta inventario y no se genera garantía de pieza."
            )
        else:
            self._piece_selection_changed()

    def _piece_selection_changed(self):
        if self.piece_external.isChecked():
            return
        item_id = self.piece_selector.currentData()
        if item_id is None:
            self.piece_info.setText("Sin pieza de inventario seleccionada.")
            return
        item = next(
            (x for x in get_inventory_items() if x.id == int(item_id)),
            None,
        )
        if item is None:
            self.piece_info.setText("La pieza seleccionada ya no está disponible.")
            return
        self.piece_info.setText(
            "{} · Existencia: {} · Se descontará 1 pieza al finalizar.".format(
                item.name,
                int(item.stock) if item.stock.is_integer() else item.stock,
            )
        )

    def _manage_inventory(self):
        dialog = InventoryManagerDialog(self)
        dialog.exec()
        self._refresh_piece_selector()

    def _piece_selection_payload(self):
        if self.piece_external.isChecked():
            return PART_EXTERNAL, None
        item_id = self.piece_selector.currentData()
        if item_id is None:
            return PART_NONE, None
        return PART_INVENTORY, int(item_id)

    def _finalize(self):
        evidence_count = get_service_order_evidence_count(self.order_id)
        if evidence_count == 0:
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

        piece_source, inventory_item_id = self._piece_selection_payload()
        try:
            result = finalize_repair(
                self.order_id,
                payment_lines=self.checkout_result.get("payment_lines", []),
                discount=self.checkout_result.get("discount", 0.0),
                changed_by=(self.user or {}).get("id"),
                print_ticket=self.ticket_check.isChecked(),
                warranty_days_override=self.checkout_result.get("warranty_days_override"),
                warranty_applies_override=self.checkout_result.get("warranty_applies_override"),
                piece_source=piece_source,
                inventory_item_id=inventory_item_id,
            )
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo finalizar la reparación",
                str(exc),
            )
            return

        warranty = (
            "Garantía: {} días.".format(result.warranty_days)
            if result.warranty_applies
            else "Garantía: NO APLICA."
        )
        GlassMessageBox.information(
            self,
            "Reparación entregada",
            "{} fue cerrada correctamente.\n"
            "Operación: {}\n"
            "Total: $ {:,.2f} {}\n"
            "{}".format(
                self.order.folio,
                result.operation_number,
                result.total,
                self.order.currency_code,
                warranty,
            ),
        )
        self.done(1)
