from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

from app.services.normal_return_service import finalize_normal_return, get_returnable_sale
from app.services.permission_service import has_permission
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


class NormalReturnDialog(GlassDialog):
    def __init__(self, parent=None, user=None):
        super().__init__(parent, "Devolución de venta")
        self.user = user
        self.sale = None
        self.quantity_boxes = {}
        self.setModal(True)
        self.resize(820, 620)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(10)

        title = QLabel("Devolución de venta")
        title.setStyleSheet("color:#292532;font-size:24px;font-weight:800;")
        root.addWidget(title)

        hint = QLabel("Busca el folio de una venta cerrada. La venta original no se modifica.")
        hint.setStyleSheet("color:#756A85;font-size:12px;")
        root.addWidget(hint)

        search_row = QHBoxLayout()
        self.folio = QLineEdit()
        self.folio.setPlaceholderText("Folio de venta · ENTER para buscar")
        self.folio.returnPressed.connect(self.lookup)
        search_row.addWidget(self.folio, 1)
        search = GlassButton("Buscar", variant=GlassButton.SECONDARY)
        search.clicked.connect(self.lookup)
        search_row.addWidget(search)
        root.addLayout(search_row)

        self.info = QLabel("Sin venta seleccionada")
        self.info.setStyleSheet("color:#6C4AB6;font-size:12px;font-weight:800;")
        root.addWidget(self.info)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["PRODUCTO", "SKU", "VENDIDO", "DEVOLVER", "IMPORTE"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        root.addWidget(self.table, 1)

        reason_row = QHBoxLayout()
        reason_row.addWidget(QLabel("Motivo:"))
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Motivo obligatorio")
        reason_row.addWidget(self.reason, 1)
        root.addLayout(reason_row)

        self.total = QLabel("DEVOLUCIÓN: $ 0.00 MXN")
        self.total.setStyleSheet("color:#6C4AB6;font-size:24px;font-weight:900;")
        self.total.setAlignment(Qt.AlignmentFlag.AlignRight)
        root.addWidget(self.total)

        footer = QHBoxLayout()
        footer.addWidget(QLabel("ESC · Cancelar"))
        footer.addStretch()
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        self.process = GlassButton("Registrar devolución", variant=GlassButton.PRIMARY)
        self.process.clicked.connect(self.finish)
        self.process.setEnabled(has_permission(self.user, "pos.sale.return"))
        if not has_permission(self.user, "pos.sale.return"):
            self.process.setToolTip("Tu rol no tiene permiso para procesar devoluciones.")
        footer.addWidget(self.process)
        root.addLayout(footer)

        self.folio.setFocus()

    def lookup(self):
        try:
            sale = get_returnable_sale(self.folio.text().strip())
        except Exception as exc:
            self.sale = None
            self.table.setRowCount(0)
            self.process.setEnabled(False)
            self.info.setText(str(exc))
            return

        self.sale = sale
        self.quantity_boxes.clear()
        self.table.setRowCount(0)
        self.info.setText(
            f"Venta {sale['operation_number']} · Total original $ {sale['total']:,.2f} MXN"
        )

        for item in sale["items"]:
            row = self.table.rowCount()
            self.table.insertRow(row)
            values = [
                item.product_name,
                item.sku or "—",
                f"{item.sold_quantity:g}",
                "",
                "$ 0.00",
            ]
            for col in (0, 1, 2):
                self.table.setItem(row, col, QTableWidgetItem(values[col]))

            quantity = QDoubleSpinBox()
            quantity.setRange(0, item.returnable_quantity)
            quantity.setDecimals(3)
            quantity.setSingleStep(1)
            quantity.setValue(0)
            quantity.valueChanged.connect(self._refresh_total)
            self.quantity_boxes[item.sale_item_id] = quantity
            self.table.setCellWidget(row, 3, quantity)
            self.table.setItem(row, 4, QTableWidgetItem("$ 0.00"))

        self._refresh_total()

    def _refresh_total(self):
        total = 0.0
        if self.sale:
            by_id = {item.sale_item_id: item for item in self.sale["items"]}
            for row, item in enumerate(self.sale["items"]):
                box = self.quantity_boxes.get(item.sale_item_id)
                quantity = box.value() if box else 0
                amount = round(quantity * by_id[item.sale_item_id].unit_price, 2)
                total += amount
                self.table.item(row, 4).setText(f"$ {amount:,.2f}")
        self.total.setText(f"DEVOLUCIÓN: $ {total:,.2f} MXN")
        self.process.setEnabled(
            bool(self.sale and total > 0 and has_permission(self.user, "pos.sale.return"))
        )

    def finish(self):
        if not has_permission(self.user, "pos.sale.return"):
            GlassMessageBox.warning(
                self, "Acción no permitida",
                "Tu rol no tiene permiso para procesar devoluciones.",
            )
            return
        if not self.sale:
            return
        items = [
            {"sale_item_id": sale_item_id, "quantity": box.value()}
            for sale_item_id, box in self.quantity_boxes.items()
            if box.value() > 0
        ]
        try:
            result = finalize_normal_return(
                self.sale["operation_number"],
                items,
                reason=self.reason.text(),
                changed_by=(self.user or {}).get("id") if isinstance(self.user, dict) else None,
            )
            self.result = result
            self.accept()
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo registrar la devolución", str(exc))

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            return
        super().keyPressEvent(event)
