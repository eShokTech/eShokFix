from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QColor, QBrush, QPainter, QPalette
from PySide6.QtWidgets import QStyledItemDelegate, QStyle, QStyleOptionViewItem
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QInputDialog,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.services.permission_service import has_permission
from app.services.inventory_service import (
    MOVEMENT_ADJUSTMENT,
    MOVEMENT_IN,
    MOVEMENT_OUT,
    adjust_inventory_stock,
    get_inventory_items,
    set_inventory_item_active,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_message_box import GlassMessageBox
from app.views.inventory_manager_dialog import InventoryCategoriesDialog, InventoryManagerDialog
from app.views.inventory_detail_dialogs import InventoryItemEditDialog, InventoryMovementHistoryDialog


class StockCellDelegate(QStyledItemDelegate):
    """Mantiene el semáforo de existencias aunque la fila esté seleccionada."""

    STOCK_ROLE = Qt.ItemDataRole.UserRole + 1
    TRACKED_ROLE = Qt.ItemDataRole.UserRole + 2

    def paint(self, painter, option, index):
        stock = index.data(self.STOCK_ROLE)
        tracked = bool(index.data(self.TRACKED_ROLE))
        selected = bool(option.state & QStyle.StateFlag.State_Selected)

        if not tracked or stock is None:
            super().paint(painter, option, index)
            return

        if float(stock) <= 0:
            background, foreground = "#D96D75", "#FFFFFF"
        elif float(stock) <= 5:
            background, foreground = "#F0D98C", "#6D5925"
        elif selected:
            background, foreground = "#E5D5F6", "#30263A"
        else:
            background, foreground = None, None

        if background:
            painter.save()
            painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(QColor(background)))
            painter.drawRect(option.rect.adjusted(0, 0, -1, -1))
            painter.restore()

            option = QStyleOptionViewItem(option)
            option.state &= ~QStyle.StateFlag.State_Selected
            option.state &= ~QStyle.StateFlag.State_HasFocus
            option.backgroundBrush = QBrush(Qt.BrushStyle.NoBrush)
            color = QColor(foreground)
            option.palette.setColor(QPalette.ColorRole.Text, color)
            option.palette.setColor(QPalette.ColorRole.HighlightedText, color)

        super().paint(painter, option, index)


class InventoryMovementDialog(GlassDialog):
    """Movimiento manual de existencias con controles UIGlass."""

    def __init__(self, item, user=None, parent=None, initial_movement=None):
        super().__init__(parent, "Movimiento de inventario")
        self.item = item
        self.user = user or {}
        self.initial_movement = initial_movement
        self.settings = QSettings("eShokTech", "eShokFix")
        self.setMinimumWidth(590)
        self.resize(660, 430)
        self.setStyleSheet("""
            QLabel { color:#292532; font-family:"Segoe UI"; }
            QLineEdit, QDoubleSpinBox {
                background:rgba(255,255,255,210);
                color:#292532;
                border:1px solid rgba(210,195,229,225);
                border-radius:11px;
                padding:7px 10px;
                min-height:34px;
                selection-background-color:#8B58C7;
            }
            QLineEdit:focus, QDoubleSpinBox:focus {
                border:1px solid #9568C9;
                background:rgba(255,255,255,245);
            }
        """)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 26, 28, 24)
        root.setSpacing(12)

        title = QLabel(self.item.name)
        title.setStyleSheet("font-size:19px;font-weight:800;color:#30263A;")
        title.setWordWrap(True)
        root.addWidget(title)

        current = QLabel(
            f"Existencia actual: {self.item.stock:g} · "
            f"Costo unitario: ${self.item.unit_cost:,.2f}"
        )
        current.setStyleSheet("color:#81748E;font-size:12px;")
        root.addWidget(current)

        movement_label = QLabel("¿QUÉ MOVIMIENTO DESEAS REALIZAR?")
        movement_label.setStyleSheet("color:#6C4AB6;font-size:11px;font-weight:800;")
        root.addWidget(movement_label)

        self.selected_movement = self.initial_movement or MOVEMENT_IN
        movement_options = QHBoxLayout()
        movement_options.setSpacing(10)
        self.movement_buttons = {}
        self.movement_labels = {}
        for label, movement_type in (
            ("Agregar", MOVEMENT_IN),
            ("Modificar", MOVEMENT_ADJUSTMENT),
            ("Restar", MOVEMENT_OUT),
        ):
            button = GlassButton(
                label,
                variant=GlassButton.PRIMARY if movement_type == self.selected_movement else GlassButton.SECONDARY,
            )
            button.setMinimumHeight(48)
            button.setMinimumWidth(150)
            button.clicked.connect(
                lambda _checked=False, kind=movement_type: self._set_movement_type(kind)
            )
            self.movement_buttons[movement_type] = button
            self.movement_labels[movement_type] = label
            movement_options.addWidget(button, 1)
        root.addLayout(movement_options)

        self.quantity = QDoubleSpinBox()
        self.quantity.setRange(0, 999999999)
        self.quantity.setDecimals(3)
        self.quantity.setValue(self.item.stock if self.selected_movement == MOVEMENT_ADJUSTMENT else 1)
        self.quantity.setToolTip(
            "Para modificar, escribe la existencia final, incluido cero. Para agregar o restar, escribe la cantidad del movimiento."
        )
        root.addWidget(self.quantity)
        self._set_movement_type(self.selected_movement)

        self.reference = QLineEdit()
        self.reference.setPlaceholderText("Motivo o referencia del movimiento (obligatorio)")
        root.addWidget(self.reference)

        hint = QLabel(
            "Agregar suma unidades, Restar las descuenta y Modificar fija la existencia final. Para Modificar, la cantidad representa el nuevo total, no la diferencia."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#81748E;font-size:11px;")
        root.addWidget(hint)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        cancel.clicked.connect(self.reject)
        save = GlassButton("Registrar movimiento", variant=GlassButton.PRIMARY)
        save.clicked.connect(self._save)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        root.addLayout(buttons)

    def _set_movement_type(self, movement_type):
        self.selected_movement = movement_type
        for kind, button in self.movement_buttons.items():
            # El tipo queda visible como una acción directa, sin desplegable.
            selected = kind == movement_type
            button.setText(("✓ " if selected else "") + self.movement_labels[kind])
            button.setEnabled(True)
            button.setToolTip("Movimiento seleccionado" if selected else "")
        if movement_type == MOVEMENT_ADJUSTMENT:
            self.quantity.setValue(self.item.stock)
        else:
            self.quantity.setValue(1)

    def _movement_label(self):
        return {
            MOVEMENT_IN: "entrada de piezas",
            MOVEMENT_OUT: "salida de piezas",
            MOVEMENT_ADJUSTMENT: "modificación de existencia total",
        }.get(self.selected_movement, "movimiento")

    def _save(self):
        if not has_permission(self.user, "inventory.stock.adjust"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para ajustar existencias de inventario.")
            return

        reference = self.reference.text().strip()
        if not reference:
            GlassMessageBox.warning(
                self, "Falta el motivo", "Escribe el motivo del movimiento para conservar su trazabilidad."
            )
            self.reference.setFocus()
            return
        if self.settings.value("inventory/confirm_manual_movements", True, type=bool):
            result = GlassMessageBox.question(
                self, "Confirmar movimiento",
                f"¿Registrar {self._movement_label()} para {self.item.name}?\n\nCantidad: {self.quantity.value():g}\nMotivo: {reference}",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if result != QMessageBox.StandardButton.Yes:
                return
        try:
            user_id = self.user.get("id") if isinstance(self.user, dict) else getattr(self.user, "id", None)
            adjust_inventory_stock(
                item_id=self.item.id,
                quantity=self.quantity.value(),
                movement_type=self.selected_movement,
                reference=reference,
                created_by=user_id,
            )
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo registrar", str(exc))
            return
        self.accept()


class InventoryView(QWidget):
    """Catálogo operativo de productos, accesorios, consumibles y piezas."""

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or getattr(parent, "user", None) or {}
        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(32, 26, 32, 24)
        root.setSpacing(12)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(3)
        title = QLabel("Productos")
        title.setStyleSheet("color:#292631;font-size:27px;font-weight:800;background:transparent;")
        subtitle = QLabel(
            "Catálogo único del negocio: productos de venta, accesorios, consumibles y piezas de reparación."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#898391;font-size:12px;background:transparent;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        back_button = GlassButton("← Atrás", variant=GlassButton.SECONDARY)
        back_button.setMinimumHeight(38)
        back_button.setMinimumWidth(94)
        back_button.clicked.connect(self._back_to_pos)
        header.addWidget(back_button, 0, Qt.AlignmentFlag.AlignVCenter)
        header.addLayout(title_box, 1)

        refresh = GlassButton("Actualizar", variant=GlassButton.SECONDARY)
        refresh.clicked.connect(self.refresh_data)
        add_product = GlassButton("＋ Agregar producto", variant=GlassButton.PRIMARY)
        add_product.clicked.connect(self._open_manager)
        add_product.setEnabled(has_permission(self.user, "inventory.product.create"))
        refresh.setMinimumHeight(44)
        refresh.setMinimumWidth(118)
        add_product.setMinimumHeight(44)
        add_product.setMinimumWidth(190)
        header.addWidget(refresh)
        header.addWidget(add_product)
        root.addLayout(header)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        categories_button = GlassButton("▦ Categorías", variant=GlassButton.SECONDARY)
        categories_button.setMinimumHeight(44)
        categories_button.setMinimumWidth(160)
        categories_button.clicked.connect(self._open_categories)
        categories_button.setEnabled(has_permission(self.user, "inventory.category.manage"))
        actions.addWidget(categories_button)
        actions.addStretch(1)
        root.addLayout(actions)

        summary = QHBoxLayout()
        summary.setSpacing(10)
        self.total_card, self.total_value = self._summary_card("PRODUCTOS ACTIVOS")
        self.low_card, self.low_value = self._summary_card("STOCK BAJO")
        self.units_card, self.units_value = self._summary_card("UNIDADES EN EXISTENCIA")
        summary.addWidget(self.total_card)
        summary.addWidget(self.low_card)
        summary.addWidget(self.units_card)
        root.addLayout(summary)

        filters = GlassCard(radius=16, shadow=False, tint="clear")
        filters_layout = QHBoxLayout(filters)
        filters_layout.setContentsMargins(12, 8, 12, 8)
        filters_layout.setSpacing(10)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar por nombre, SKU o categoría…")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setStyleSheet("""
            QLineEdit {
                background:rgba(255,255,255,205); color:#30263A;
                border:1px solid rgba(215,201,231,220); border-radius:11px;
                padding:7px 11px; min-height:34px;
            }
            QLineEdit:focus { border:1px solid #9568C9; }
        """)
        self.search_input.textChanged.connect(self._render_rows)
        self.low_only = GlassComboBox()
        self.low_only.addItem("Todos los productos", False)
        self.low_only.addItem("Solo stock bajo", True)
        self.low_only.setCurrentIndex(0)
        self.low_only.setMinimumWidth(175)
        self.low_only.currentIndexChanged.connect(self._render_rows)
        filters_layout.addWidget(self.search_input, 1)
        filters_layout.addWidget(self.low_only)
        root.addWidget(filters)

        table_card = GlassCard(radius=18, shadow=True, tint="soft")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(12, 12, 12, 12)
        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels([
            "SKU", "Producto", "Categoría", "Existencia", "Mínimo", "Costo", "Venta", "Acción"
        ])
        self.table.setAlternatingRowColors(False)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        for column, width in {0:110, 2:140, 3:95, 4:85, 5:110, 6:110, 7:310}.items():
            self.table.setColumnWidth(column, width)
        self.table.setStyleSheet("""
            QTableWidget {
                background:rgba(255,255,255,150); color:#342B3D;
                border:1px solid rgba(218,205,233,190); border-radius:12px;
                gridline-color:rgba(221,211,235,150); selection-background-color:#E5D5F6;
                selection-color:#30263A;
            }
            QHeaderView::section {
                background:rgba(237,228,247,220); color:#6C4AB6;
                border:none; border-bottom:1px solid rgba(208,190,229,220);
                padding:9px 6px; font-size:11px; font-weight:800;
            }
            QTableWidget::item { padding:6px; border:none; }
            QTableWidget::item:selected {
                background-color:#E5D5F6;
                color:#30263A;
                border:1px solid #C6A8E8;
                border-radius:5px;
            }
            QTableWidget::item:focus { outline:none; border:none; }
        """)
        self.table.setItemDelegateForColumn(3, StockCellDelegate(self.table))
        table_layout.addWidget(self.table, 1)
        self.empty_label = QLabel("No hay productos que coincidan con la búsqueda.")
        self.empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_label.setStyleSheet("color:#897D96;font-size:12px;padding:12px;")
        table_layout.addWidget(self.empty_label)
        root.addWidget(table_card, 1)

        self._items = []
        self.settings = QSettings("eShokTech", "eShokFix")
        show_prices = self.settings.value("inventory/show_cost_price_columns", True, type=bool)
        self.table.setColumnHidden(
            5, (not show_prices) or not has_permission(self.user, "inventory.cost.view")
        )
        self.table.setColumnHidden(6, not show_prices)

    def _summary_card(self, label):
        card = GlassCard(radius=16, shadow=False, tint="clear")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)
        caption = QLabel(label)
        caption.setStyleSheet("color:#887B96;font-size:10px;font-weight:800;")
        value = QLabel("0")
        value.setStyleSheet("color:#382B48;font-size:22px;font-weight:800;")
        layout.addWidget(caption)
        layout.addWidget(value)
        return card, value

    def _back_to_pos(self):
        """Regresa al POS desde el catálogo abierto dentro de POS."""
        window = self.window()
        if hasattr(window, "change_page"):
            window.change_page(4)

    def _ensure_action_permission(self, permission_key, action_label):
        if has_permission(self.user, permission_key):
            return True
        GlassMessageBox.warning(
            self, "Acción no permitida",
            f"Tu rol no tiene permiso para {action_label}. Solicita autorización al administrador.",
        )
        return False


    def refresh_data(self):
        if hasattr(self, "table"):
            show_prices = self.settings.value("inventory/show_cost_price_columns", True, type=bool)
            self.table.setColumnHidden(5, not show_prices)
            self.table.setColumnHidden(6, not show_prices)
        try:
            self._items = get_inventory_items(active_only=True)
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo cargar el inventario", str(exc))
            self._items = []
        low = [
            item for item in self._items
            if item.requires_inventory and (
                item.stock <= 5
                or (item.minimum_stock > 0 and item.stock <= item.minimum_stock)
            )
        ]
        self.total_value.setText(str(len(self._items)))
        self.low_value.setText(str(len(low)))
        self.units_value.setText(f"{sum(item.stock for item in self._items):,.3f}".rstrip("0").rstrip("."))
        self._render_rows()

    @staticmethod
    def _stock_alert_font(cell):
        font = cell.font()
        font.setBold(True)
        return font

    def _render_rows(self, *_args):
        if not hasattr(self, "table"):
            return
        query = self.search_input.text().strip().casefold()
        low_only = bool(self.low_only.currentData())
        rows = [
            item for item in self._items
            if (not query or query in item.name.casefold()
                or query in item.sku.casefold()
                or query in item.category.casefold())
            and (not low_only or (
                item.requires_inventory and (
                    item.stock <= 5
                    or (item.minimum_stock > 0 and item.stock <= item.minimum_stock)
                )
            ))
        ]
        self.table.setRowCount(0)
        for item in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            values = [
                item.sku or "—",
                item.name,
                item.category or "GENERAL",
                f"{item.stock:g}" if item.requires_inventory else "—",
                f"{item.minimum_stock:g}" if item.requires_inventory else "—",
                f"${item.unit_cost:,.2f}",
                f"${item.sale_price:,.2f}",
            ]
            for column, value in enumerate(values):
                cell = QTableWidgetItem(value)
                if column in (3, 4, 5, 6):
                    cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if column == 3:
                    cell.setData(StockCellDelegate.STOCK_ROLE, float(item.stock))
                    cell.setData(StockCellDelegate.TRACKED_ROLE, bool(item.requires_inventory))
                    if item.requires_inventory and item.stock <= 0:
                        cell.setFont(self._stock_alert_font(cell))
                self.table.setItem(row, column, cell)
            self.table.item(row, 0).setData(Qt.ItemDataRole.UserRole, item.id)
            action_host = QWidget()
            action_layout = QHBoxLayout(action_host)
            action_layout.setContentsMargins(3, 3, 3, 3)
            action_layout.setSpacing(4)
            edit = GlassButton("Editar", variant=GlassButton.GHOST)
            edit.setMinimumHeight(40)
            edit.setMinimumWidth(82)
            edit.setEnabled(has_permission(self.user, "inventory.product.edit"))
            edit.clicked.connect(lambda _checked=False, selected=item: self._open_edit(selected))
            history = GlassButton("Movimientos", variant=GlassButton.GHOST)
            history.setMinimumHeight(40)
            history.setMinimumWidth(112)
            history.setEnabled(has_permission(self.user, "inventory.history.view"))
            history.clicked.connect(lambda _checked=False, selected=item: self._open_history(selected))
            movement = GlassButton("Inventario", variant=GlassButton.SECONDARY)
            movement.setMinimumHeight(40)
            movement.setMinimumWidth(100)
            movement.setEnabled(has_permission(self.user, "inventory.stock.adjust"))
            movement.clicked.connect(lambda _checked=False, selected=item: self._open_movement(selected))
            deactivate = GlassButton("Desactivar", variant=GlassButton.DANGER)
            deactivate.setMinimumHeight(40)
            deactivate.setMinimumWidth(92)
            deactivate.setEnabled(has_permission(self.user, "inventory.product.deactivate"))
            deactivate.clicked.connect(
                lambda _checked=False, selected=item: self._set_item_active(selected, False)
            )
            if not item.requires_inventory:
                movement.setText("Sin stock")
                movement.setEnabled(False)
                movement.setToolTip("Este producto se vende sin controlar existencias.")
            action_layout.addWidget(edit)
            action_layout.addWidget(history)
            action_layout.addWidget(movement)
            action_layout.addWidget(deactivate)
            self.table.setCellWidget(row, 7, action_host)
            self.table.setRowHeight(row, 56)
        self.empty_label.setVisible(not rows)
        self.table.setVisible(bool(rows))

    def _set_item_active(self, item, active):
        permission = "inventory.product.deactivate"
        if not has_permission(self.user, permission):
            GlassMessageBox.warning(
                self, "Acción no permitida",
                "Tu rol no tiene permiso para desactivar productos.",
            )
            return
        action = "desactivar" if not active else "reactivar"
        reason, accepted = QInputDialog.getText(
            self,
            "Motivo del cambio",
            f"Indica el motivo para {action} «{item.name}»:",
        )
        reason = reason.strip()
        if not accepted:
            return
        if not reason:
            GlassMessageBox.warning(
                self, "Motivo obligatorio",
                "Debes indicar un motivo para conservar la trazabilidad.",
            )
            return
        confirmation = GlassMessageBox.question(
            self,
            "Confirmar desactivación",
            f"¿Deseas desactivar «{item.name}»? No se borrarán sus movimientos ni su historial.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirmation != QMessageBox.StandardButton.Yes:
            return
        try:
            user_id = self.user.get("id") if isinstance(self.user, dict) else getattr(self.user, "id", None)
            set_inventory_item_active(
                item.id, active, changed_by=user_id, reason=reason
            )
            self.refresh_data()
        except Exception as exc:
            GlassMessageBox.warning(
                self, "No se pudo desactivar el producto", str(exc)
            )

    def _selected_item(self):
        row = self.table.currentRow()
        if row < 0:
            GlassMessageBox.information(self, "Selecciona un producto", "Selecciona primero un producto de la tabla.")
            return None
        cell = self.table.item(row, 0)
        item_id = cell.data(Qt.ItemDataRole.UserRole) if cell else None
        return next((item for item in self._items if item.id == item_id), None)

    def _edit_selected(self):
        item = self._selected_item()
        if item is not None:
            self._open_edit(item)

    def _move_selected(self, movement_type):
        item = self._selected_item()
        if item is None:
            return
        dialog = InventoryMovementDialog(
            item, user=self.user, parent=self, initial_movement=movement_type
        )
        if dialog.exec():
            self.refresh_data()

    def _history_selected(self):
        item = self._selected_item()
        if item is not None:
            self._open_history(item)

    def _open_categories(self):
        if not self._ensure_action_permission("inventory.category.manage", "administrar categorías de inventario"):
            return

        dialog = InventoryCategoriesDialog(self, user=self.user)
        dialog.exec()

    def _open_manager(self):
        if not self._ensure_action_permission("inventory.product.create", "agregar productos o piezas al catálogo"):
            return

        dialog = InventoryManagerDialog(self)
        dialog.setWindowTitle("Administrar inventario")
        if dialog.exec():
            self.refresh_data()
        else:
            # El diálogo también puede haber registrado movimientos antes de cerrarse.
            self.refresh_data()

    def _open_edit(self, item):
        if not self._ensure_action_permission("inventory.product.edit", "editar productos del inventario"):
            return

        dialog = InventoryItemEditDialog(item, user=self.user, parent=self)
        if dialog.exec():
            self.refresh_data()

    def _open_history(self, item):
        if not self._ensure_action_permission("inventory.history.view", "consultar historial de movimientos"):
            return

        InventoryMovementHistoryDialog(item, parent=self).exec()

    def _open_movement(self, item):
        if not self._ensure_action_permission("inventory.stock.adjust", "ajustar manualmente las existencias"):
            return

        if not item.requires_inventory:
            GlassMessageBox.information(
                self, "Sin control de inventario",
                "Este producto está configurado para venderse sin descontar existencias."
            )
            return
        dialog = InventoryMovementDialog(item, user=self.user, parent=self)
        if dialog.exec():
            self.refresh_data()
