from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QCheckBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QInputDialog,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtGui import QColor, QPainter, QPainterPath, QShortcut

from app.models.repair_pos import RepairPaymentLine
from app.services.client_service import search_clients
from app.services.inventory_service import get_inventory_items
from app.services.client_service import get_client, search_clients
from app.services.permission_service import has_permission
from app.services.normal_pos_service import (
    finalize_normal_sale,
    prepare_normal_sale,
)
from app.services import commercial_rules_service, pos_parked_ticket_service
from app.views.normal_return_view import NormalReturnDialog
from app.views.closed_ticket_view import show_closed_ticket_message
from app.views.ticket_history_view import TicketHistoryDialog
from app.services.repair_pos_service import (
    get_enabled_currencies,
    get_enabled_payment_methods,
    get_exchange_rate,
)
from app.ui.components.glass_button import GlassButton
from app.views.clients_view import ClientDialog
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox


class ProductSearchDialog(GlassDialog):
    def __init__(self, parent=None, title="Buscar producto"):
        super().__init__(parent, title)
        self.selected_item = None
        self.setModal(True)
        self.resize(760, 560)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(10)

        title_label = QLabel(title)
        title_label.setStyleSheet("font-size:22px;font-weight:800;color:#292532;")
        root.addWidget(title_label)

        self.search = QLineEdit()
        self.search.setPlaceholderText("F10 · Buscar por nombre o código")
        self.search.textChanged.connect(self.refresh)
        root.addWidget(self.search)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["SKU", "PRODUCTO", "PRECIO", "EXISTENCIA"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.doubleClicked.connect(lambda _index: self.accept_selected())
        root.addWidget(self.table, 1)

        footer = QHBoxLayout()
        footer.addWidget(QLabel("ENTER · Aceptar    ESC · Cancelar"))
        footer.addStretch()
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        cancel.set_icon_symbol("×", QColor("#8B58C7"))
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        root.addLayout(footer)

        self.refresh()
        self.search.setFocus()

        QShortcut(QKeySequence("F10"), self, activated=self.search.setFocus)
        QShortcut(QKeySequence("Return"), self, activated=self.accept_selected)
        QShortcut(QKeySequence("Enter"), self, activated=self.accept_selected)

    def refresh(self):
        needle = self.search.text().strip().lower()
        items = get_inventory_items(active_only=True)
        if needle:
            items = [
                item for item in items
                if needle in item.name.lower()
                or needle in item.sku.lower()
            ]

        self.table.setRowCount(0)
        for item in items:
            row = self.table.rowCount()
            self.table.insertRow(row)
            values = [
                item.sku or "—",
                item.name,
                f"$ {item.sale_price:,.2f}",
                f"{item.stock:g}" if item.requires_inventory else "—",
            ]
            for col, value in enumerate(values):
                cell = QTableWidgetItem(value)
                cell.setData(Qt.ItemDataRole.UserRole, item.id)
                self.table.setItem(row, col, cell)

        if self.table.rowCount():
            self.table.selectRow(0)

    def accept_selected(self):
        row = self.table.currentRow()
        if row < 0:
            return
        item_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        for item in get_inventory_items(active_only=True):
            if item.id == item_id:
                self.selected_item = item
                break
        if self.selected_item is not None:
            self.accept()


class PriceVerifierDialog(GlassDialog):
    def __init__(self, parent=None):
        super().__init__(parent, "Verificador de precios")
        self.setModal(True)
        self.resize(620, 420)

        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 22)
        root.setSpacing(12)

        eyebrow = QLabel("MOSTRADOR")
        eyebrow.setStyleSheet("color:#6C4AB6;font-size:11px;font-weight:800;")
        root.addWidget(eyebrow)

        title = QLabel("Verificador de precios")
        title.setStyleSheet("color:#292532;font-size:25px;font-weight:800;")
        root.addWidget(title)

        hint = QLabel("F9 abre este verificador. Escanea el código o escribe el SKU.")
        hint.setStyleSheet("color:#756A85;font-size:12px;")
        root.addWidget(hint)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Código de barras / SKU")
        self.search.returnPressed.connect(self.lookup)
        root.addWidget(self.search)

        self.result_card = GlassCard(radius=20, shadow=True, tint="soft")
        result_layout = QVBoxLayout(self.result_card)
        result_layout.setContentsMargins(20, 18, 20, 18)

        self.product_label = QLabel("Sin producto")
        self.product_label.setStyleSheet("color:#292532;font-size:18px;font-weight:800;")
        self.price_label = QLabel("$ 0.00")
        self.price_label.setStyleSheet("color:#6C4AB6;font-size:34px;font-weight:900;")
        self.stock_label = QLabel("")
        self.stock_label.setStyleSheet("color:#756A85;font-size:12px;")
        result_layout.addWidget(self.product_label)
        result_layout.addWidget(self.price_label)
        result_layout.addWidget(self.stock_label)
        root.addWidget(self.result_card)

        footer = QHBoxLayout()
        footer.addWidget(QLabel("F10 · Buscar por descripción"))
        footer.addStretch()
        close = GlassButton("Cerrar", variant=GlassButton.SECONDARY)
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        root.addLayout(footer)

        self.search.setFocus()
        QShortcut(QKeySequence("F10"), self, activated=self.open_search)
        QShortcut(QKeySequence("Escape"), self, activated=self.reject)

    def lookup(self):
        needle = self.search.text().strip().lower()
        if not needle:
            return
        matches = [
            item for item in get_inventory_items(active_only=True)
            if item.sku.lower() == needle or item.name.lower() == needle
        ]
        if not matches:
            matches = [
                item for item in get_inventory_items(active_only=True)
                if needle in item.sku.lower() or needle in item.name.lower()
            ]
        if not matches:
            self.product_label.setText("Producto no encontrado")
            self.price_label.setText("$ 0.00")
            self.stock_label.setText("")
            return
        item = matches[0]
        self.product_label.setText(item.name)
        self.price_label.setText(f"$ {item.sale_price:,.2f}")
        self.stock_label.setText(
            f"SKU: {item.sku or '—'}   ·   Existencia: {item.stock:g}"
        )

    def open_search(self):
        dialog = ProductSearchDialog(self, "Buscar producto para verificar")
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected_item:
            self.search.setText(dialog.selected_item.sku or dialog.selected_item.name)
            self.lookup()


class NormalCheckoutDialog(GlassDialog):
    def __init__(self, parent, items, client_id=None, user=None, notes=""):
        super().__init__(parent, "Cobro de venta")
        self.items = items
        self.client_id = client_id
        self.user = user
        self.notes = notes or ""
        self.payment_rows = []
        self.fidelity_applied = False

        self.setModal(True)
        self.resize(780, 650)
        self._build_ui()
        self._add_payment_row()
        self._refresh()

        QShortcut(QKeySequence("F1"), self, activated=lambda: self.finish(True))
        QShortcut(QKeySequence("F2"), self, activated=lambda: self.finish(False))
        QShortcut(QKeySequence("Escape"), self, activated=self.reject)

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(10)

        title = QLabel("Cobro de venta")
        title.setStyleSheet("color:#292532;font-size:24px;font-weight:800;")
        root.addWidget(title)

        self.total_label = QLabel("$ 0.00")
        self.total_label.setStyleSheet("color:#6C4AB6;font-size:34px;font-weight:900;")
        root.addWidget(self.total_label)

        self.fidelity_checkbox = QCheckBox("Aplicar beneficio de Fidelidad")
        self.fidelity_checkbox.setStyleSheet(
            "color:#6C4AB6;font-size:13px;font-weight:700;padding:4px;"
        )
        self.fidelity_checkbox.setEnabled(False)
        self.fidelity_checkbox.toggled.connect(self._refresh)
        root.addWidget(self.fidelity_checkbox)

        self.payment_host = QVBoxLayout()
        self.payment_host.setSpacing(7)
        root.addLayout(self.payment_host)

        add = GlassButton("+ Agregar forma de pago", variant=GlassButton.SECONDARY)
        add.set_icon_symbol("+", QColor("#8B58C7"))
        add.clicked.connect(self._add_payment_row)
        root.addWidget(add, 0, Qt.AlignmentFlag.AlignLeft)

        self.status = QLabel("")
        self.status.setStyleSheet("color:#756A85;font-size:12px;font-weight:700;")
        root.addWidget(self.status)

        notes_label = QLabel("NOTAS DE LA VENTA")
        notes_label.setStyleSheet("color:#82778F;font-size:10px;font-weight:900;")
        root.addWidget(notes_label)
        self.notes_input = QLineEdit()
        self.notes_input.setPlaceholderText("Nota para el ticket")
        self.notes_input.setText(self.notes)
        root.addWidget(self.notes_input)

        footer = QHBoxLayout()
        footer.addWidget(QLabel("F1 · Cobrar e imprimir    F2 · Cobrar sin ticket    ESC · Cancelar"))
        footer.addStretch()
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        root.addLayout(footer)

    def _add_payment_row(self):
        methods = get_enabled_payment_methods()
        currencies = get_enabled_currencies()

        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(7)

        method = QComboBox()
        method.addItems(methods)
        currency = QComboBox()
        currency.addItems(currencies)
        amount = QDoubleSpinBox()
        amount.setRange(0, 999999999)
        amount.setDecimals(2)
        amount.setPrefix("$ ")
        reference = QLineEdit()
        reference.setPlaceholderText("Referencia")

        remove = GlassButton("×", variant=GlassButton.GHOST)
        remove.setFixedWidth(38)
        remove.clicked.connect(lambda: self._remove_payment_row(row))

        for widget in (method, currency, amount, reference):
            layout.addWidget(widget, 1)
        layout.addWidget(remove)

        for widget in (method, currency, amount, reference):
            if hasattr(widget, "currentTextChanged"):
                widget.currentTextChanged.connect(self._refresh)
            elif hasattr(widget, "valueChanged"):
                widget.valueChanged.connect(self._refresh)
            else:
                widget.textChanged.connect(self._refresh)

        self.payment_rows.append((row, method, currency, amount, reference))
        self.payment_host.addWidget(row)

    def _remove_payment_row(self, row):
        if len(self.payment_rows) <= 1:
            return
        for record in list(self.payment_rows):
            if record[0] is row:
                self.payment_rows.remove(record)
                row.deleteLater()
                break
        self._refresh()

    def _lines(self):
        return [
            RepairPaymentLine(
                payment_method=method.currentText(),
                currency_code=currency.currentText(),
                received_amount=amount.value(),
                exchange_rate=get_exchange_rate(currency.currentText()),
                reference=reference.text().strip(),
            )
            for _, method, currency, amount, reference in self.payment_rows
            if amount.value() > 0
        ]

    def _refresh(self):
        try:
            lines = self._lines()
            base_draft = prepare_normal_sale(
                self.items,
                client_id=self.client_id,
                payment_lines=lines,
                print_ticket=True,
            )
            eligible = bool(
                self.client_id is not None
                and commercial_rules_service.get_fidelity_eligibility(
                    self.client_id,
                    purchase_amount=base_draft.subtotal,
                )
                and commercial_rules_service.calculate_fidelity_benefit(
                    base_draft.subtotal
                ) > 0
            )
            can_apply_fidelity = eligible and has_permission(self.user, "pos.fidelity.apply")
            self.fidelity_checkbox.setEnabled(can_apply_fidelity)
            if not can_apply_fidelity and self.fidelity_checkbox.isChecked():
                self.fidelity_checkbox.blockSignals(True)
                self.fidelity_checkbox.setChecked(False)
                self.fidelity_checkbox.blockSignals(False)

            self.fidelity_applied = can_apply_fidelity and self.fidelity_checkbox.isChecked()
            draft = prepare_normal_sale(
                self.items,
                client_id=self.client_id,
                payment_lines=lines,
                print_ticket=True,
                fidelity_applied=self.fidelity_applied,
            )
            if eligible and can_apply_fidelity:
                benefit = commercial_rules_service.calculate_fidelity_benefit(
                    base_draft.subtotal
                )
                self.fidelity_checkbox.setText(
                    f"Aplicar beneficio de Fidelidad · Ahorras $ {benefit:,.2f}"
                )
            elif eligible:
                self.fidelity_checkbox.setText(
                    "Fidelidad disponible · requiere autorización"
                )
            else:
                self.fidelity_checkbox.setText(
                    "Fidelidad disponible para clientes que cumplan las condiciones"
                )
            self.total_label.setText(f"$ {draft.total:,.2f} MXN")
            if draft.is_fully_paid:
                self.status.setText(
                    f"COBRADO · Cambio: $ {draft.total_change_base:,.2f}"
                )
                self.status.setStyleSheet("color:#5D8A64;font-size:12px;font-weight:800;")
            else:
                self.status.setText(
                    f"FALTA $ {draft.total - draft.total_applied:,.2f}"
                )
                self.status.setStyleSheet("color:#7A3E52;font-size:12px;font-weight:800;")
        except Exception as exc:
            self.status.setText(str(exc))

    def edit_notes(self):
        from PySide6.QtWidgets import QInputDialog
        value, ok = QInputDialog.getText(
            self,
            "Notas del ticket",
            "Nota:",
            QLineEdit.EchoMode.Normal,
            self.notes,
        )
        if ok:
            self.notes = value.strip()
            self.notes_input.setText(self.notes)

    def finish(self, print_ticket):
        if not has_permission(self.user, "pos.sale.create"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para cerrar ventas.")
            return
        if self.fidelity_applied and not has_permission(self.user, "pos.fidelity.apply"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para aplicar beneficios de Fidelidad en ventas.")
            return
        try:
            self.notes = self.notes_input.text().strip()
            lines = self._lines()
            draft = prepare_normal_sale(
                self.items,
                client_id=self.client_id,
                payment_lines=lines,
                print_ticket=print_ticket,
                fidelity_applied=self.fidelity_applied,
            )
            if not draft.is_fully_paid:
                raise ValueError("La venta no está completamente pagada.")
            result = finalize_normal_sale(
                self.items,
                client_id=self.client_id,
                payment_lines=lines,
                changed_by=(self.user or {}).get("id") if isinstance(self.user, dict) else None,
                print_ticket=print_ticket,
                notes=self.notes,
                fidelity_applied=self.fidelity_applied,
            )
            self.result = result
            self.accept()
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo cobrar", str(exc))


class StarChargeButton(GlassButton):
    """Botón F12 de cobro con brillo orbital permanente, discreto y elegante."""

    def __init__(self, text="F12 · COBRAR", parent=None):
        super().__init__(text, parent=parent, variant=GlassButton.PRIMARY)
        self._phase = 0.0
        self.setMinimumHeight(66)
        self.setMinimumWidth(210)
        self.setMaximumWidth(300)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(42)

    def _animate(self):
        self._phase = (self._phase + 0.055) % 1.0
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        rect = self.rect().adjusted(2, 2, -2, -2)
        center = rect.center()

        # Tres puntos luminosos recorren el borde del botón.
        for offset, radius, alpha in (
            (0.00, 2.1, 205),
            (0.33, 1.5, 145),
            (0.66, 1.2, 100),
        ):
            t = (self._phase + offset) % 1.0
            perimeter = 2 * (rect.width() + rect.height())
            distance = t * perimeter

            if distance < rect.width():
                x = rect.left() + distance
                y = rect.top()
            elif distance < rect.width() + rect.height():
                x = rect.right()
                y = rect.top() + distance - rect.width()
            elif distance < 2 * rect.width() + rect.height():
                x = rect.right() - (distance - rect.width() - rect.height())
                y = rect.bottom()
            else:
                x = rect.left()
                y = rect.bottom() - (
                    distance - 2 * rect.width() - rect.height()
                )

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 255, 255, alpha))
            painter.drawEllipse(
                int(x - radius),
                int(y - radius),
                int(radius * 2),
                int(radius * 2),
            )

        # Destello orbital pequeño, no invasivo.
        orbit = QPainterPath()
        orbit.moveTo(center.x() - 26, center.y() + 11)
        orbit.cubicTo(
            center.x() - 8,
            center.y() + 22,
            center.x() + 13,
            center.y() + 20,
            center.x() + 27,
            center.y() + 7,
        )
        painter.setPen(QColor(255, 255, 255, 45))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(orbit)
        painter.end()


class NormalPOSView(QWidget):
    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user
        self.cart = []
        self.client_id = None
        self._build_ui()
        self._install_shortcuts()

    def _icon_button(self, text, symbol, handler, variant=GlassButton.SECONDARY, icon_color="#8B58C7", height=38):
        button = GlassButton(text, variant=variant)
        button.set_icon_symbol(symbol, QColor(icon_color))
        button.setMinimumHeight(height)
        button.clicked.connect(handler)
        return button

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(9)

        # =====================================================
        # ACCIONES PRINCIPALES
        # =====================================================
        top = QHBoxLayout()
        top.setSpacing(8)
        for label, symbol, color, handler in [
            ("F2 · Clientes", "●", "#8B58C7", self.select_client),
            ("F3 · Productos", "▣", "#9A6BCE", self._visual_products),
            ("Reportes", "▥", "#A16AD6", self._visual_reports),
        ]:
            button = self._icon_button(label, symbol, handler, GlassButton.PRIMARY, color, 42)
            top.addWidget(button, 1)
        root.addLayout(top)

        # =====================================================
        # BARRA DE PRODUCTOS + ENTER FISICO
        # =====================================================
        search_card = GlassCard(radius=20, shadow=True, tint="soft")
        search_layout = QHBoxLayout(search_card)
        search_layout.setContentsMargins(12, 10, 12, 10)
        search_layout.setSpacing(8)

        self.search = QLineEdit()
        self.search.setPlaceholderText(
            "Código de barras · SKU · Nombre del producto"
        )
        self.search.returnPressed.connect(self.add_search_product)
        search_layout.addWidget(self.search, 1)

        find = self._icon_button(
            "ENTER · Buscar / Agregar", "↵", self.add_search_product,
            GlassButton.SECONDARY, "#8B58C7", 42
        )
        find.setMinimumWidth(170)
        search_layout.addWidget(find)
        root.addWidget(search_card)

        # =====================================================
        # HERRAMIENTAS DEL POS
        # =====================================================
        tools_card = GlassCard(radius=20, shadow=True, tint="clear")
        tools_layout = QHBoxLayout(tools_card)
        tools_layout.setContentsMargins(12, 10, 12, 10)
        tools_layout.setSpacing(7)

        tool_actions = [
            ("INS · Varios", "🗂️", "#8B58C7", self._visual_misc),
            ("Ctrl+P · Producto común", "📄", "#A16AD6", self.open_common_product),
            ("F9 · Verificador", "🖥️", "#6F62C4", self.open_verifier),
            ("F10 · Búsqueda", "⌕", "#8B58C7", self.open_product_search),
            ("F11 · Mayoreo", "🏷️", "#A16AD6", self._visual_wholesale),
            ("F7 · Entradas", "↑", "#2E8B57", self._visual_cash_in),
            ("F8 · Salidas", "↓", "#D32F2F", self._visual_cash_out),
            ("DEL · Eliminar", "×", "#8B58C7", self.remove_selected),
        ]
        for label, symbol, color, handler in tool_actions:
            button = self._icon_button(label, symbol, handler, GlassButton.GHOST, color, 34)
            tools_layout.addWidget(button, 1)
        root.addWidget(tools_card)

        # =====================================================
        # TABLA COMPLETA DEL POS
        # =====================================================
        table_card = GlassCard(radius=22, shadow=True, tint="soft")
        table_layout = QVBoxLayout(table_card)
        table_layout.setContentsMargins(12, 10, 12, 10)
        table_layout.setSpacing(6)

        self.cart_table = QTableWidget(0, 6)
        self.cart_table.setHorizontalHeaderLabels([
            "CÓDIGO DE BARRAS",
            "NOMBRE DE PRODUCTO",
            "PRECIO DE VENTA",
            "CANTIDAD",
            "IMPORTE",
            "EXISTENCIA",
        ])
        self.cart_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.cart_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.cart_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        header = self.cart_table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, header.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, header.ResizeMode.Stretch)
        header.setSectionResizeMode(2, header.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(3, header.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, header.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, header.ResizeMode.ResizeToContents)
        table_layout.addWidget(self.cart_table, 1)
        root.addWidget(table_card, 1)

        # =====================================================
        # PIE: TICKETS A LA IZQUIERDA / COBRO A LA DERECHA
        # =====================================================
        footer = QHBoxLayout()
        footer.setSpacing(12)

        ticket_tools = GlassCard(radius=20, shadow=True, tint="clear")
        ticket_layout = QHBoxLayout(ticket_tools)
        ticket_layout.setContentsMargins(12, 10, 12, 10)
        ticket_layout.setSpacing(8)

        change = self._icon_button("F5 · Cambiar", "⇄", self._visual_change_ticket, GlassButton.SECONDARY, "#8B58C7", 34)
        pending = self._icon_button("F6 · Pendiente", "◷", self._visual_park_ticket, GlassButton.SECONDARY, "#8B58C7", 34)
        delete_ticket = GlassButton("Eliminar", variant=GlassButton.SECONDARY)
        delete_ticket.setMinimumHeight(34)
        delete_ticket.clicked.connect(self._visual_delete_ticket)
        ticket_layout.addWidget(change)
        ticket_layout.addWidget(pending)
        ticket_layout.addWidget(delete_ticket)
        ticket_layout.addStretch(1)

        client_ref = GlassCard(radius=20, shadow=False, tint="soft")
        client_layout = QHBoxLayout(client_ref)
        client_layout.setContentsMargins(10, 7, 10, 7)
        client_icon = QLabel("●")
        client_icon.setStyleSheet(
            "color:#8B58C7;font-size:10px;font-weight:900;background:transparent;"
        )
        client_layout.addWidget(client_icon)
        self.client_ref_label = QLabel("Cliente: Ocasional")
        self.client_ref_label.setStyleSheet(
            "color:#756A85;font-size:10px;font-weight:700;background:transparent;"
        )
        client_layout.addWidget(self.client_ref_label)
        client_layout.addStretch(1)

        left_footer = QVBoxLayout()
        left_footer.setSpacing(6)
        left_footer.addWidget(ticket_tools)
        left_footer.addWidget(client_ref)
        footer.addLayout(left_footer, 1)

        right_footer = QVBoxLayout()
        right_footer.setSpacing(6)

        total_row = GlassCard(radius=20, shadow=True, tint="clear")
        total_layout = QHBoxLayout(total_row)
        total_layout.setContentsMargins(18, 10, 18, 10)
        total_caption = QLabel("TOTAL:")
        total_caption.setStyleSheet(
            "color:#82778F;font-size:12px;font-weight:900;background:transparent;"
        )
        total_layout.addWidget(total_caption)
        total_layout.addStretch(1)
        self.total = QLabel("$ 0.00")
        self.total.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.total.setStyleSheet(
            "color:#633FA0;font-size:38px;font-weight:900;background:transparent;"
        )
        total_layout.addWidget(self.total)
        right_footer.addWidget(total_row)

        charge = StarChargeButton("F12 · COBRAR")
        charge.set_icon_symbol("▣", QColor("#FFFFFF"))
        charge.setMinimumHeight(60)
        charge.setMaximumWidth(300)
        charge.clicked.connect(self.open_checkout)
        charge.setEnabled(has_permission(self.user, "pos.sale.create"))
        right_footer.addWidget(charge)

        quick_actions = QHBoxLayout()
        quick_actions.setSpacing(7)
        reprint = self._icon_button("Reimprimir último ticket", "⎙", self._visual_reprint, GlassButton.GHOST, "#8B58C7", 34)
        reprint.setEnabled(has_permission(self.user, "pos.ticket.history"))
        sales = self._icon_button("Ventas y devoluciones del día", "▤", self.open_ticket_history, GlassButton.SECONDARY, "#8B58C7", 34)
        sales.setEnabled(has_permission(self.user, "pos.ticket.history"))
        quick_actions.addWidget(reprint, 1)
        quick_actions.addWidget(sales, 1)
        right_footer.addLayout(quick_actions)
        right_footer_widget = QWidget()
        right_footer_widget.setLayout(right_footer)
        right_footer_widget.setMaximumWidth(340)
        footer.addWidget(right_footer_widget, 0, Qt.AlignmentFlag.AlignRight)

        root.addLayout(footer)

        self._style_pos_controls()

    def _style_pos_controls(self):
        # Acabado GlassUI uniforme para controles que no son GlassButton.
        base = (
            "QLineEdit, QComboBox, QDoubleSpinBox, QListWidget, QTableWidget {"
            "background:rgba(255,255,255,155);"
            "color:#292532;"
            "border:1px solid rgba(105,91,122,80);"
            "border-radius:14px;"
            "padding:8px 11px;"
            "selection-background-color:rgba(147,103,207,55);"
            "selection-color:#292532;"
            "}"
            "QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {"
            "border:1px solid rgba(147,103,207,150);"
            "background:rgba(255,255,255,190);"
            "}"
            "QListWidget::item, QTableWidget::item {"
            "padding:7px;"
            "border-radius:8px;"
            "}"
            "QListWidget::item:selected, QTableWidget::item:selected {"
            "background:#E5D5F6;"
            "color:#30263A;"
            "border:1px solid #C6A8E8;"
            "}"
            "QListWidget::item:focus, QTableWidget::item:focus {"
            "outline:none;"
            "border:none;"
            "}"
            "QHeaderView::section {"
            "background:rgba(147,103,207,25);"
            "color:#633FA0;"
            "border:none;"
            "padding:8px 6px;"
            "font-weight:800;"
            "}"
        )
        self.setStyleSheet(base)

    def _install_shortcuts(self):
        QShortcut(QKeySequence("F1"), self, activated=lambda: None)
        QShortcut(QKeySequence("F2"), self, activated=self.select_client)
        QShortcut(QKeySequence("F3"), self, activated=self._visual_products)
        QShortcut(QKeySequence("F5"), self, activated=self._visual_change_ticket)
        QShortcut(QKeySequence("F6"), self, activated=self._visual_park_ticket)
        QShortcut(QKeySequence("F7"), self, activated=self._visual_cash_in)
        QShortcut(QKeySequence("F8"), self, activated=self._visual_cash_out)
        QShortcut(QKeySequence("F9"), self, activated=self.open_verifier)
        QShortcut(QKeySequence("F10"), self, activated=self.open_product_search)
        QShortcut(QKeySequence("F11"), self, activated=self._visual_wholesale)
        QShortcut(QKeySequence("F12"), self, activated=self.open_checkout)
        QShortcut(QKeySequence("Ctrl+P"), self, activated=self.open_common_product)
        QShortcut(QKeySequence("Delete"), self, activated=self.remove_selected)
        QShortcut(QKeySequence("Escape"), self, activated=self.clear_search_focus)
        QShortcut(QKeySequence("+"), self, activated=lambda: self.change_selected_quantity(1))
        QShortcut(QKeySequence("-"), self, activated=lambda: self.change_selected_quantity(-1))

    def _visual_message(self, title, message):
        GlassMessageBox.information(self, title, message)

    def _visual_misc(self):
        self._visual_message("INS · Varios", "Espacio preparado para artículos y operaciones varias.")

    def _visual_products(self):
        window = self.window()
        if hasattr(window, "change_page"):
            window.change_page(3)
            return
        self._visual_message("F3 · Productos", "No se pudo abrir el catálogo de productos.")

    def _visual_reports(self):
        """Abre el módulo general de reportes desde el acceso que vive dentro de POS."""
        window = self.window()
        if hasattr(window, "change_page"):
            window.change_page(5)
            return
        GlassMessageBox.warning(
            self,
            "Reportes",
            "No se pudo localizar la navegación principal de eShokFix.",
        )

    def _visual_change_ticket(self):
        tickets = pos_parked_ticket_service.list_parked_tickets()
        if not tickets:
            GlassMessageBox.information(self, "Tickets pendientes", "No hay tickets guardados.")
            return
        labels = [
            f"{ticket['ticket_name']} · {ticket['item_count']} artículo(s) · "
            f"{ticket['client_name'] or 'Cliente ocasional'} · {ticket['updated_at']}"
            for ticket in tickets
        ]
        selected, ok = QInputDialog.getItem(
            self, "Cambiar ticket", "Selecciona el ticket que deseas recuperar:",
            labels, 0, False,
        )
        if not ok:
            return
        ticket = tickets[labels.index(selected)]
        if self.cart:
            answer = QMessageBox.question(
                self, "Guardar ticket actual",
                "El ticket actual tiene productos. ¿Deseas guardarlo antes de cambiar?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No |
                QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Yes,
            )
            if answer == QMessageBox.StandardButton.Cancel:
                return
            if answer == QMessageBox.StandardButton.Yes:
                name, accepted = QInputDialog.getText(
                    self, "Guardar ticket actual", "Nombre del ticket:"
                )
                if not accepted:
                    return
                try:
                    pos_parked_ticket_service.save_parked_ticket(
                        self.cart, ticket_name=name, client_id=self.client_id,
                        created_by=(self.user or {}).get("id") if isinstance(self.user, dict) else None,
                    )
                except Exception as exc:
                    GlassMessageBox.warning(self, "No se pudo guardar", str(exc))
                    return
        self.cart = list(ticket["cart"])
        self.client_id = ticket["client_id"]
        client = get_client(self.client_id) if self.client_id else None
        self.client_ref_label.setText(
            f"Cliente: {client.name}" if client else "Cliente: Ocasional"
        )
        self.refresh_cart()
        try:
            pos_parked_ticket_service.delete_parked_ticket(ticket["id"])
        except Exception as exc:
            GlassMessageBox.warning(
                self, "Ticket recuperado con aviso",
                f"El ticket se cargó, pero no pudo retirarse de pendientes: {exc}",
            )

    def _visual_park_ticket(self):
        if not self.cart:
            GlassMessageBox.information(self, "Ticket pendiente", "Agrega productos antes de guardar el ticket.")
            return
        name, accepted = QInputDialog.getText(
            self, "Guardar ticket pendiente", "Nombre o referencia del ticket:"
        )
        if not accepted:
            return
        try:
            pos_parked_ticket_service.save_parked_ticket(
                self.cart, ticket_name=name, client_id=self.client_id,
                created_by=(self.user or {}).get("id") if isinstance(self.user, dict) else None,
            )
            self.clear_cart()
            self.client_id = None
            self.client_ref_label.setText("Cliente: Ocasional")
            GlassMessageBox.information(self, "Ticket guardado", "El ticket quedó guardado y puedes recuperarlo con F5.")
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar el ticket", str(exc))

    def _open_cash_movement(self, movement_type):
        if not has_permission(self.user, "cash.movement.create"):
            GlassMessageBox.warning(
                self, "Acción no permitida",
                "Tu rol no tiene permiso para registrar movimientos manuales de efectivo.",
            )
            return
        window = self.window()
        cash_view = getattr(window, "cash_page", None)
        if cash_view is None or not hasattr(window, "change_page"):
            GlassMessageBox.warning(
                self, "Caja no disponible",
                "No se pudo abrir el módulo de caja. Entra desde el menú principal.",
            )
            return
        window.change_page(8)
        cash_view._register_manual_cash(movement_type)

    def _visual_cash_in(self):
        self._open_cash_movement("INGRESO")

    def _visual_cash_out(self):
        self._open_cash_movement("SALIDA")

    def _visual_wholesale(self):
        self._visual_message("F11 · Mayoreo", "Aquí se aplicarán los precios de mayoreo configurados en Productos.")

    def _visual_delete_ticket(self):
        tickets = pos_parked_ticket_service.list_parked_tickets()
        if not tickets:
            GlassMessageBox.information(self, "Tickets pendientes", "No hay tickets guardados para eliminar.")
            return
        labels = [
            f"{ticket['ticket_name']} · {ticket['item_count']} artículo(s) · "
            f"{ticket['updated_at']}"
            for ticket in tickets
        ]
        selected, ok = QInputDialog.getItem(
            self, "Eliminar ticket pendiente", "Selecciona el ticket:",
            labels, 0, False,
        )
        if not ok:
            return
        ticket = tickets[labels.index(selected)]
        answer = QMessageBox.question(
            self, "Confirmar eliminación",
            f"¿Eliminar definitivamente '{ticket['ticket_name']}'? Esta acción no se puede deshacer.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            pos_parked_ticket_service.delete_parked_ticket(ticket["id"])
            GlassMessageBox.information(self, "Ticket eliminado", "El ticket pendiente fue eliminado.")
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo eliminar", str(exc))

    def _visual_reprint(self):
        if not has_permission(self.user, "pos.ticket.history"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no puede reimprimir tickets.")
            return
        try:
            from app.services.ticket_history_service import search_ticket_history
            records = search_ticket_history(operation_type="VENTA", limit=1)
            if not records:
                GlassMessageBox.information(self, "Reimpresión", "Todavía no hay ventas cerradas para reimprimir.")
                return
            record = records[0]
            from app.services.ticket_service import print_ticket
            print_ticket(record["id"])
            GlassMessageBox.information(
                self, "Ticket enviado",
                f"Se envió a impresión la venta {record['operation_number']}.",
            )
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo imprimir", str(exc))

    def open_common_product(self):
        if not has_permission(self.user, "pos.sale.create"):
            GlassMessageBox.warning(
                self, "Acción no permitida",
                "Tu rol no tiene permiso para agregar productos a una venta.",
            )
            return

        dialog = GlassDialog(self, "Producto rápido")
        dialog.setModal(True)
        dialog.resize(480, 360)
        root = QVBoxLayout(dialog)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(12)

        title = QLabel("Agregar producto no inventariable")
        title.setStyleSheet("color:#292532;font-size:21px;font-weight:800;")
        root.addWidget(title)
        hint = QLabel(
            "Crea un concepto vendible sin afectar existencias. "
            "Quedará guardado en el catálogo para volver a utilizarlo."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#756A85;font-size:12px;")
        root.addWidget(hint)

        name_input = QLineEdit()
        name_input.setPlaceholderText("Nombre del producto o concepto")
        root.addWidget(name_input)

        price_input = QDoubleSpinBox()
        price_input.setRange(0.01, 999999999)
        price_input.setDecimals(2)
        price_input.setPrefix("$ ")
        price_input.setValue(1.00)
        root.addWidget(price_input)

        footer = QHBoxLayout()
        footer.addStretch()
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        cancel.clicked.connect(dialog.reject)
        save = GlassButton("Crear y agregar", variant=GlassButton.PRIMARY)
        save.clicked.connect(dialog.accept)
        footer.addWidget(cancel)
        footer.addWidget(save)
        root.addLayout(footer)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        name = name_input.text().strip()
        if not name:
            GlassMessageBox.warning(self, "Falta el nombre", "Escribe el nombre del producto.")
            return
        try:
            from app.services.inventory_service import create_inventory_item
            item = create_inventory_item(
                name=name,
                category="GENERAL",
                stock=0,
                minimum_stock=0,
                unit_cost=0,
                sale_price=price_input.value(),
                description="Producto rápido creado desde POS",
                requires_inventory=False,
                changed_by=(self.user or {}).get("id") if isinstance(self.user, dict) else None,
            )
            self.add_item(item)
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo crear el producto", str(exc))

    def refresh_products(self):
        # Compatibilidad con el flujo anterior. El POS actual ya no usa
        # una lista lateral de productos; la búsqueda trabaja directamente
        # sobre el campo superior y la tabla del ticket.
        return

    def add_search_product(self):
        needle = self.search.text().strip().lower()
        if not needle:
            return
        items = [
            item for item in get_inventory_items(active_only=True)
            if item.sku.lower() == needle or item.name.lower() == needle
        ]
        if not items:
            items = [
                item for item in get_inventory_items(active_only=True)
                if needle in item.sku.lower() or needle in item.name.lower()
            ]
        if items:
            self.add_item(items[0])
            self.search.selectAll()

    def add_list_product(self, row):
        item_id = row.data(Qt.ItemDataRole.UserRole)
        for item in get_inventory_items(active_only=True):
            if item.id == item_id:
                self.add_item(item)
                break

    def add_item(self, item):
        if item.sale_price <= 0:
            GlassMessageBox.warning(
                self,
                "Producto sin precio",
                f"'{item.name}' no tiene precio de venta configurado.",
            )
            return
        for line in self.cart:
            if line["inventory_item_id"] == item.id:
                if item.requires_inventory and line["quantity"] + 1 > item.stock:
                    GlassMessageBox.information(
                        self, "Existencia insuficiente",
                        f"No hay suficientes unidades de '{item.name}' en inventario."
                    )
                    return
                line["quantity"] += 1
                self.refresh_cart()
                return
        self.cart.append({
            "inventory_item_id": item.id,
            "quantity": 1,
        })
        self.refresh_cart()

    def refresh_cart(self):
        self.cart_table.setRowCount(0)
        total = 0.0
        for line in self.cart:
            item = next(
                (x for x in get_inventory_items(active_only=True)
                 if x.id == line["inventory_item_id"]),
                None,
            )
            if item is None:
                continue
            amount = item.sale_price * line["quantity"]
            total += amount
            row = self.cart_table.rowCount()
            self.cart_table.insertRow(row)
            values = [
                item.sku or "—",
                item.name,
                f"$ {item.sale_price:,.2f}",
                f"{line['quantity']:g}",
                f"$ {amount:,.2f}",
                f"{item.stock:g}" if item.requires_inventory else "—",
            ]
            for col, value in enumerate(values):
                cell = QTableWidgetItem(value)
                if col == 4:
                    cell.setBackground(QColor(235, 220, 249, 190))
                    cell.setForeground(QColor(92, 48, 145, 255))
                    font = cell.font()
                    font.setBold(True)
                    cell.setFont(font)
                self.cart_table.setItem(row, col, cell)
        self.total.setText(f"$ {total:,.2f}")

    def remove_selected(self):
        row = self.cart_table.currentRow()
        if row < 0 or row >= len(self.cart):
            return
        self.cart.pop(row)
        self.refresh_cart()

    def change_selected_quantity(self, delta):
        row = self.cart_table.currentRow()
        if row < 0 or row >= len(self.cart):
            return
        line = self.cart[row]
        item = next(
            (x for x in get_inventory_items(active_only=True)
             if x.id == line["inventory_item_id"]),
            None,
        )
        if item is None:
            return
        new_qty = line["quantity"] + delta
        if new_qty <= 0:
            self.cart.pop(row)
        elif not item.requires_inventory or new_qty <= item.stock:
            line["quantity"] = new_qty
        self.refresh_cart()

    def open_product_search(self):
        dialog = ProductSearchDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected_item:
            self.add_item(dialog.selected_item)
            self.refresh_products()

    def open_verifier(self):
        PriceVerifierDialog(self).exec()

    def select_client(self):
        dialog = ClientSelectDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.client_id = dialog.client_id
            self.client_ref_label.setText(dialog.client_name)

    def clear_cart(self):
        self.cart.clear()
        self.refresh_cart()

    def clear_search_focus(self):
        self.search.clearFocus()

    def open_cash_cuts(self):
        window = self.window()
        if hasattr(window, "change_page"):
            window.change_page(8)

    def open_returns(self):
        if not has_permission(self.user, "pos.sale.return"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para procesar devoluciones.")
            return
        dialog = NormalReturnDialog(self, user=self.user)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh_products()

    def open_ticket_history(self):
        if not has_permission(self.user, "pos.ticket.history"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para consultar el historial de tickets.")
            return
        TicketHistoryDialog(self).exec()

    def open_checkout(self):
        if not has_permission(self.user, "pos.sale.create"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para registrar ventas.")
            return
        if not self.cart:
            GlassMessageBox.warning(self, "Venta vacía", "Agrega al menos un producto.")
            return
        dialog = NormalCheckoutDialog(
            self,
            self.cart,
            client_id=self.client_id,
            user=self.user,
        )
        if dialog.exec() == QDialog.DialogCode.Accepted:
            result = dialog.result or {}
            operation = result.get("operation")
            if operation is not None:
                operation_id = int(operation.id)
                message = (
                    f"La venta {operation.operation_number} fue cerrada correctamente.\n"
                    f"Total: $ {float(operation.total):,.2f} {operation.currency_code}."
                )
                if result.get("print_ticket"):
                    try:
                        from app.services.ticket_service import print_ticket
                        print_ticket(operation_id)
                    except Exception as exc:
                        GlassMessageBox.warning(
                            self,
                            "Venta cerrada, impresión pendiente",
                            f"La venta quedó cerrada correctamente, pero no se pudo imprimir el ticket.\n\n{exc}",
                        )
                    show_closed_ticket_message(
                        self,
                        operation_id,
                        "Venta cerrada",
                        message,
                    )
                else:
                    GlassMessageBox.information(self, "Venta cerrada", message)

            self.clear_cart()
            self.client_id = None
            self.client_ref_label.setText("Cliente: Ocasional")


class ClientSelectDialog(GlassDialog):
    """Centro de clientes del POS: buscar, crear, consultar y seleccionar."""

    def __init__(self, parent=None):
        super().__init__(parent, "Clientes")
        self.user = getattr(parent, "user", None) or {}
        self.client_id = None
        self.client_name = "Cliente: Ocasional"
        self.resize(820, 610)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Clientes")
        title.setStyleSheet("color:#292532;font-size:23px;font-weight:800;")
        header.addWidget(title)
        header.addStretch()

        new_button = GlassButton("➕  Nuevo cliente", variant=GlassButton.PRIMARY)
        new_button.setMinimumHeight(40)
        new_button.clicked.connect(self.new_client)
        new_button.setEnabled(has_permission(self.user, "clients.create"))
        header.addWidget(new_button)
        root.addLayout(header)

        self.search = QLineEdit()
        self.search.setPlaceholderText("🔎  Buscar por nombre, teléfono, WhatsApp o correo")
        self.search.textChanged.connect(self.refresh)
        root.addWidget(self.search)

        body = QHBoxLayout()
        body.setSpacing(10)

        self.list = QListWidget()
        self.list.itemSelectionChanged.connect(self.show_selected)
        self.list.itemDoubleClicked.connect(lambda _item: self.accept_selected())
        body.addWidget(self.list, 3)

        self.details = GlassCard(radius=18, shadow=True, tint="soft")
        details_layout = QVBoxLayout(self.details)
        details_layout.setContentsMargins(16, 14, 16, 14)
        details_layout.setSpacing(8)

        details_title = QLabel("Ficha del cliente")
        details_title.setStyleSheet("color:#292532;font-size:16px;font-weight:800;")
        details_layout.addWidget(details_title)

        self.details_label = QLabel("Selecciona un cliente para consultar sus datos.")
        self.details_label.setWordWrap(True)
        self.details_label.setStyleSheet("color:#625C6B;font-size:12px;background:transparent;")
        details_layout.addWidget(self.details_label)

        self.history = QListWidget()
        self.history.setMinimumHeight(150)
        details_layout.addWidget(self.history, 1)

        body.addWidget(self.details, 2)
        root.addLayout(body, 1)

        footer = QHBoxLayout()
        occasional = GlassButton("Cliente ocasional", variant=GlassButton.SECONDARY)
        occasional.clicked.connect(self.clear_client)
        footer.addWidget(occasional)
        footer.addStretch()

        self.view_button = GlassButton("📋  Ver ficha", variant=GlassButton.SECONDARY)
        self.view_button.setEnabled(False)
        self.view_button.clicked.connect(self.show_client_history)
        footer.addWidget(self.view_button)

        self.select_button = GlassButton("👤  Seleccionar", variant=GlassButton.PRIMARY)
        self.select_button.setEnabled(False)
        self.select_button.clicked.connect(self.accept_selected)
        footer.addWidget(self.select_button)

        close = GlassButton("Cancelar", variant=GlassButton.GHOST)
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        root.addLayout(footer)

        self.refresh()
        self.search.setFocus()
        QShortcut(QKeySequence("Return"), self, activated=self.accept_selected)
        QShortcut(QKeySequence("Enter"), self, activated=self.accept_selected)

    def refresh(self):
        self.list.clear()
        for client in search_clients(self.search.text().strip()):
            item = QListWidgetItem(
                f"{client.name}  ·  {client.phone or 'sin teléfono'}"
            )
            item.setData(Qt.ItemDataRole.UserRole, client.id)
            self.list.addItem(item)
        self.details_label.setText("Selecciona un cliente para consultar sus datos.")
        self.history.clear()
        self.view_button.setEnabled(False)
        self.select_button.setEnabled(False)

    def selected_client(self):
        item = self.list.currentItem()
        if item is None:
            return None
        return get_client(int(item.data(Qt.ItemDataRole.UserRole)))

    def show_selected(self):
        client = self.selected_client()
        if client is None:
            self.view_button.setEnabled(False)
            self.select_button.setEnabled(False)
            return
        self.details_label.setText(
            f"<b>{client.name}</b><br><br>"
            f"Teléfono: {client.phone or 'No registrado'}<br>"
            f"WhatsApp: {client.whatsapp or 'No registrado'}<br>"
            f"Correo: {client.email or 'No registrado'}"
        )
        self.view_button.setEnabled(True)
        self.select_button.setEnabled(True)
        self.show_client_history()

    def show_client_history(self):
        client = self.selected_client()
        if client is None:
            return
        from app.services.ticket_history_service import search_ticket_history

        self.history.clear()
        records = search_ticket_history(client=client.name, limit=100)
        if not records:
            self.history.addItem("Sin ventas o reparaciones cerradas registradas.")
            return
        for record in records:
            kind = "Venta" if record["operation_type"] == "VENTA" else "Reparación"
            date = (record["closed_at"] or record["created_at"] or "")[:10]
            folio = record["operation_number"] or record["service_folio"] or "Sin folio"
            self.history.addItem(
                f"{date}  ·  {kind}  ·  {folio}  ·  "
                f"$ {record['total']:,.2f} {record['currency_code']}"
            )

    def new_client(self):
        if not has_permission(self.user, "clients.create"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para registrar clientes nuevos.")
            return

        dialog = ClientDialog(parent=self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh()

    def accept_selected(self):
        client = self.selected_client()
        if client is None:
            return
        self.client_id = int(client.id)
        self.client_name = f"Cliente: {client.name}"
        self.accept()

    def clear_client(self):
        self.client_id = None
        self.client_name = "Cliente: Ocasional"
        self.accept()
