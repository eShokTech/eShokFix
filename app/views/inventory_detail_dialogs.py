from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractSpinBox, QCheckBox, QDoubleSpinBox, QFormLayout, QGraphicsOpacityEffect, QHBoxLayout,
    QLabel, QLineEdit, QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QWidget,
)

from app.services.permission_service import has_permission
from app.services.inventory_service import (
    get_inventory_categories, get_inventory_movements, update_inventory_item,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


def _money_field(field):
    field.setRange(0, 999999999)
    field.setDecimals(2)
    field.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
    field.setKeyboardTracking(False)
    field.setGroupSeparatorShown(False)


class InventoryItemEditDialog(GlassDialog):
    """Edición comercial del producto sin cambiar el stock directamente."""

    def __init__(self, item, user=None, parent=None):
        super().__init__(parent, "Editar producto")
        self.item = item
        self.user = user or {}
        self.setMinimumSize(620, 650)
        self.resize(700, 720)
        self.setStyleSheet("""
            QLabel { color:#292532; font-family:"Segoe UI"; }
            QLineEdit, QDoubleSpinBox {
                background:rgba(255,255,255,218); color:#292532;
                border:1px solid rgba(210,195,229,225); border-radius:12px;
                padding:8px 11px; min-height:36px; selection-background-color:#8B58C7;
            }
            QLineEdit:focus, QDoubleSpinBox:focus {
                border:1px solid #9568C9; background:rgba(255,255,255,245);
            }
            QCheckBox { color:#463753; font-size:12px; font-weight:650; spacing:9px; }
            QCheckBox::indicator { width:20px; height:20px; }
            QCheckBox::indicator:unchecked { border:1px solid #BBAACF; border-radius:6px; background:white; }
            QCheckBox::indicator:checked { border:1px solid #8B58C7; border-radius:6px; background:#8B58C7; }
        """)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        root.setSpacing(12)
        title = QLabel("Editar producto")
        title.setStyleSheet("font-size:22px;font-weight:800;color:#30263A;")
        subtitle = QLabel("Los cambios comerciales quedan registrados. Las existencias solo cambian mediante un movimiento de inventario.")
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#81748E;font-size:12px;")
        root.addWidget(title)
        root.addWidget(subtitle)

        form = QFormLayout()
        form.setSpacing(10)
        self.sku = QLineEdit(self.item.sku)
        self.name = QLineEdit(self.item.name)
        self.description = QLineEdit(getattr(self.item, "description", ""))
        self.category = GlassComboBox()
        self.category.setPlaceholderText("Seleccionar categoría")
        categories = get_inventory_categories()
        current_category = self.item.category or "GENERAL"
        if current_category and current_category not in categories:
            categories.append(current_category)
            categories.sort(key=str.casefold)
        for category in categories:
            self.category.addItem(category, category)
        self.category.setCurrentText(current_category)

        self.sale_unit = GlassComboBox()
        self.sale_unit.addItem("Por unidad", "UNIDAD")
        self.sale_unit.addItem("Por paquete", "PAQUETE")
        self.sale_unit.setCurrentIndex(1 if getattr(self.item, "sale_unit", "UNIDAD") == "PAQUETE" else 0)

        self.requires_inventory = QCheckBox("Este producto requiere control de inventario")
        self.requires_inventory.setChecked(bool(getattr(self.item, "requires_inventory", True)))

        self.minimum = QDoubleSpinBox()
        self.minimum.setRange(0, 999999999)
        self.minimum.setDecimals(0)
        self.minimum.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.minimum.setKeyboardTracking(False)
        self.minimum.setValue(self.item.minimum_stock)
        self.minimum_label = QLabel("Stock mínimo")
        self.minimum_label_opacity = QGraphicsOpacityEffect(self.minimum_label)
        self.minimum_label_opacity.setOpacity(1.0)
        self.minimum_label.setGraphicsEffect(self.minimum_label_opacity)
        self.minimum_opacity = QGraphicsOpacityEffect(self.minimum)
        self.minimum_opacity.setOpacity(1.0)
        self.minimum.setGraphicsEffect(self.minimum_opacity)
        self.minimum.setEnabled(self.requires_inventory.isChecked())
        self.minimum_label.setEnabled(self.requires_inventory.isChecked())
        self.requires_inventory.toggled.connect(self._set_inventory_controls_enabled)
        self.cost = QDoubleSpinBox()
        _money_field(self.cost)
        self.cost.setValue(self.item.unit_cost)
        self.cost_label = QLabel("Precio de costo ($)")
        can_view_cost = has_permission(self.user, "inventory.cost.view")
        can_edit_cost = has_permission(self.user, "inventory.cost.edit")
        self.cost.setVisible(can_view_cost)
        self.cost_label.setVisible(can_view_cost)
        self.cost.setEnabled(can_edit_cost)
        self.sale = QDoubleSpinBox()
        _money_field(self.sale)
        self.sale.setValue(self.item.sale_price)
        self.sale_label = QLabel("Precio de venta ($)")
        self.sale.setEnabled(has_permission(self.user, "inventory.price.edit"))
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Motivo obligatorio para auditoría")

        form.addRow("SKU / Código", self.sku)
        form.addRow("Nombre *", self.name)
        form.addRow("Descripción", self.description)
        form.addRow("Categoría", self.category)
        form.addRow("Se vende por", self.sale_unit)
        form.addRow("", self.requires_inventory)
        form.addRow(self.minimum_label, self.minimum)
        form.addRow(self.cost_label, self.cost)
        form.addRow(self.sale_label, self.sale)
        form.addRow("Motivo del cambio *", self.reason)
        root.addLayout(form, 1)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        cancel.setMinimumHeight(42)
        cancel.clicked.connect(self.reject)
        save = GlassButton("Guardar cambios", variant=GlassButton.PRIMARY)
        save.setMinimumHeight(42)
        save.clicked.connect(self._save)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        root.addLayout(buttons)
        self._set_inventory_controls_enabled(self.requires_inventory.isChecked())

    def _set_inventory_controls_enabled(self, enabled):
        enabled = bool(enabled)
        self.minimum.setEnabled(enabled)
        self.minimum_label.setEnabled(enabled)
        opacity = 1.0 if enabled else 0.38
        self.minimum_opacity.setOpacity(opacity)
        self.minimum_label_opacity.setOpacity(opacity)

    def _save(self):
        if not has_permission(self.user, "inventory.product.edit"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para editar productos.")
            return

        reason = self.reason.text().strip()
        if not self.name.text().strip() or not reason:
            GlassMessageBox.warning(
                self, "Faltan datos", "El nombre y el motivo del cambio son obligatorios."
            )
            return
        try:
            user_id = self.user.get("id") if isinstance(self.user, dict) else getattr(self.user, "id", None)
            update_inventory_item(
                self.item.id,
                name=self.name.text(),
                sku=self.sku.text(),
                category=self.category.currentData() or self.category.currentText(),
                description=self.description.text(),
                sale_unit=self.sale_unit.currentData() or "UNIDAD",
                requires_inventory=self.requires_inventory.isChecked(),
                minimum_stock=self.minimum.value() if self.requires_inventory.isChecked() else 0,
                unit_cost=self.cost.value(),
                sale_price=self.sale.value(),
                changed_by=user_id,
                reason=reason,
            )
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar", str(exc))
            return
        self.accept()


class InventoryMovementHistoryDialog(GlassDialog):
    """Historial de movimientos de inventario en solo lectura."""

    def __init__(self, item, parent=None):
        super().__init__(parent, "Historial de inventario")
        self.item = item
        self.resize(920, 520)
        self.setMinimumSize(700, 420)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(10)
        title = QLabel(f"Movimientos · {self.item.name}")
        title.setStyleSheet("color:#30263A;font-size:19px;font-weight:800;")
        root.addWidget(title)
        table = QTableWidget(0, 6)
        table.setHorizontalHeaderLabels([
            "Fecha", "Movimiento", "Cantidad", "Antes", "Después", "Referencia"
        ])
        table.verticalHeader().setVisible(False)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        table.setStyleSheet("""
            QTableWidget {
                background:rgba(255,255,255,150); color:#342B3D;
                border:1px solid rgba(218,205,233,190); border-radius:12px;
                gridline-color:rgba(221,211,235,150); selection-background-color:rgba(164,116,219,45);
            }
            QHeaderView::section {
                background:rgba(237,228,247,220); color:#6C4AB6;
                border:none; padding:8px; font-size:11px; font-weight:800;
            }
        """)
        try:
            movements = get_inventory_movements(self.item.id)
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo cargar el historial", str(exc))
            movements = []
        for movement in movements:
            row = table.rowCount()
            table.insertRow(row)
            values = [
                movement["created_at"].replace("T", " "),
                movement["movement_type"], f'{movement["quantity"]:g}',
                f'{movement["stock_before"]:g}', f'{movement["stock_after"]:g}',
                movement["reference"] or "—",
            ]
            for column, value in enumerate(values):
                cell = QTableWidgetItem(value)
                if column in (2, 3, 4):
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(row, column, cell)
            table.setRowHeight(row, 36)
        root.addWidget(table, 1)
        close = GlassButton("Cerrar", variant=GlassButton.SECONDARY)
        close.clicked.connect(self.accept)
        root.addWidget(close, 0, Qt.AlignmentFlag.AlignRight)
