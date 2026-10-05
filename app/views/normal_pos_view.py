from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from PySide6.QtGui import QColor, QPainter, QPainterPath, QShortcut

from app.models.repair_pos import RepairPaymentLine
from app.services.client_service import search_clients
from app.services.inventory_service import get_inventory_items
from app.services.normal_pos_service import (
    finalize_normal_sale,
    prepare_normal_sale,
)
from app.views.normal_return_view import NormalReturnDialog
from app.views.closed_ticket_view import show_closed_ticket_message
from app.views.ticket_history_view import TicketHistoryDialog
from app.services.repair_pos_service import (
    get_enabled_currencies,
    get_enabled_payment_methods,
    get_exchange_rate,
)
from app.ui.components.glass_button import GlassButton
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
                f"{item.stock:g}",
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
    def __init__(self, parent, items, client_id=None, user=None):
        super().__init__(parent, "Cobro de venta")
        self.items = items
        self.client_id = client_id
        self.user = user
        self.notes = ""
        self.payment_rows = []

        self.setModal(True)
        self.resize(780, 650)
        self._build_ui()
        self._add_payment_row()
        self._refresh()

        QShortcut(QKeySequence("F1"), self, activated=lambda: self.finish(True))
        QShortcut(QKeySequence("F2"), self, activated=lambda: self.finish(False))
        QShortcut(QKeySequence("F4"), self, activated=self.edit_notes)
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

        self.payment_host = QVBoxLayout()
        self.payment_host.setSpacing(7)
        root.addLayout(self.payment_host)

        add = GlassButton("+ Agregar forma de pago", variant=GlassButton.SECONDARY)
        add.clicked.connect(self._add_payment_row)
        root.addWidget(add, 0, Qt.AlignmentFlag.AlignLeft)

        self.status = QLabel("")
        self.status.setStyleSheet("color:#756A85;font-size:12px;font-weight:700;")
        root.addWidget(self.status)

        self.notes_label = QLabel("Notas: Sin notas")
        self.notes_label.setStyleSheet("color:#756A85;font-size:11px;")
        root.addWidget(self.notes_label)

        footer = QHBoxLayout()
        footer.addWidget(QLabel("F1 · Cobrar e imprimir    F2 · Cobrar sin ticket    F4 · Notas    ESC · Cancelar"))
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
            draft = prepare_normal_sale(
                self.items,
                client_id=self.client_id,
                payment_lines=self._lines(),
                print_ticket=True,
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
            self.notes_label.setText(f"Notas: {self.notes or 'Sin notas'}")

    def finish(self, print_ticket):
        try:
            lines = self._lines()
            draft = prepare_normal_sale(
                self.items,
                client_id=self.client_id,
                payment_lines=lines,
                print_ticket=print_ticket,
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
        self.setMinimumWidth(230)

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
        self.sale_notes = ""
        self._build_ui()
        self._install_shortcuts()
        self.refresh_products()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 20, 26, 20)
        root.setSpacing(11)

        # =====================================================
        # CABECERA
        # =====================================================
        header_card = GlassCard(radius=22, shadow=True, tint="clear")
        header = QHBoxLayout(header_card)
        header.setContentsMargins(18, 14, 18, 14)
        header.setSpacing(12)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)

        eyebrow = QLabel("F1 · PUNTO DE VENTA")
        eyebrow.setStyleSheet(
            "color:#6C4AB6;font-size:9px;font-weight:900;"
            "letter-spacing:1px;background:transparent;"
        )
        title = QLabel("POS Normal")
        title.setStyleSheet(
            "color:#292532;font-size:25px;font-weight:900;background:transparent;"
        )
        subtitle = QLabel("Venta rápida · productos · servicios · clientes")
        subtitle.setStyleSheet(
            "color:#756A85;font-size:10px;background:transparent;"
        )
        title_box.addWidget(eyebrow)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        self.header_client_label = QLabel("Cliente: Ocasional")
        self.header_client_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.header_client_label.setMinimumWidth(155)
        self.header_client_label.setStyleSheet(
            "color:#633FA0;font-size:11px;font-weight:800;"
            "background:rgba(147,103,207,30);"
            "border:1px solid rgba(147,103,207,72);"
            "border-radius:14px;padding:8px 14px;"
        )
        header.addWidget(self.header_client_label, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addWidget(header_card)

        # =====================================================
        # MAPA DE ATAJOS, EN DOS FILAS SIMETRICAS
        # =====================================================
        shortcuts_card = GlassCard(radius=20, shadow=True, tint="soft")
        shortcuts = QVBoxLayout(shortcuts_card)
        shortcuts.setContentsMargins(12, 10, 12, 10)
        shortcuts.setSpacing(7)

        row1 = QHBoxLayout()
        row1.setSpacing(7)
        row2 = QHBoxLayout()
        row2.setSpacing(7)

        actions1 = [
            ("F2 · Clientes", self.select_client),
            ("F3 · Productos", self._visual_products),
            ("F4 · Inventario", self._visual_inventory),
            ("F5 · Cambiar", self._visual_change_ticket),
            ("F6 · Pendiente", self._visual_park_ticket),
        ]
        actions2 = [
            ("F7 · Entradas", self._visual_cash_in),
            ("F8 · Salidas", self._visual_cash_out),
            ("F10 · Buscar", self.open_product_search),
            ("F11 · Mayoreo", self._visual_wholesale),
            ("Ctrl+P · Producto común", self.open_common_product),
        ]

        for label, handler in actions1:
            button = GlassButton(label, variant=GlassButton.SECONDARY)
            button.setMinimumHeight(38)
            button.setSizePolicy(
                button.sizePolicy().horizontalPolicy(),
                button.sizePolicy().verticalPolicy(),
            )
            button.clicked.connect(handler)
            row1.addWidget(button, 1)

        for label, handler in actions2:
            button = GlassButton(label, variant=GlassButton.SECONDARY)
            button.setMinimumHeight(38)
            button.clicked.connect(handler)
            row2.addWidget(button, 1)

        shortcuts.addLayout(row1)
        shortcuts.addLayout(row2)
        root.addWidget(shortcuts_card)

        # =====================================================
        # CUERPO PRINCIPAL
        # =====================================================
        body = QHBoxLayout()
        body.setSpacing(12)

        # -----------------------------------------------------
        # IZQUIERDA: CATALOGO + TICKET
        # -----------------------------------------------------
        left = GlassCard(radius=22, shadow=True, tint="soft")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(16, 15, 16, 15)
        ll.setSpacing(9)

        catalog_title = QLabel("PRODUCTOS")
        catalog_title.setStyleSheet(
            "color:#6C4AB6;font-size:10px;font-weight:900;"
            "letter-spacing:1px;background:transparent;"
        )
        ll.addWidget(catalog_title)

        search_row = QHBoxLayout()
        search_row.setSpacing(8)
        self.search = QLineEdit()
        self.search.setPlaceholderText(
            "F10 · Busca por nombre, SKU o código de barras"
        )
        self.search.returnPressed.connect(self.add_search_product)
        search_row.addWidget(self.search, 1)

        find = GlassButton("Buscar", variant=GlassButton.SECONDARY)
        find.setMinimumWidth(94)
        find.clicked.connect(self.open_product_search)
        search_row.addWidget(find)
        ll.addLayout(search_row)

        self.product_list = QListWidget()
        self.product_list.setMinimumHeight(105)
        self.product_list.itemDoubleClicked.connect(self.add_list_product)
        ll.addWidget(self.product_list, 1)

        ticket_header = QHBoxLayout()
        ticket_title = QLabel("TICKET ACTUAL")
        ticket_title.setStyleSheet(
            "color:#6C4AB6;font-size:10px;font-weight:900;"
            "letter-spacing:1px;background:transparent;"
        )
        ticket_header.addWidget(ticket_title)
        ticket_header.addStretch()

        ticket_hint = QLabel("DEL · eliminar artículo")
        ticket_hint.setStyleSheet(
            "color:#887C94;font-size:9px;background:transparent;"
        )
        ticket_header.addWidget(ticket_hint)
        ll.addLayout(ticket_header)

        self.cart_table = QTableWidget(0, 5)
        self.cart_table.setHorizontalHeaderLabels(
            ["PRODUCTO", "CANT.", "PRECIO", "IMPORTE", ""]
        )
        self.cart_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.cart_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.cart_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        ll.addWidget(self.cart_table, 3)

        cart_actions = QHBoxLayout()
        cart_actions.setSpacing(8)
        remove = GlassButton("DEL · Eliminar", variant=GlassButton.GHOST)
        remove.clicked.connect(self.remove_selected)
        clear = GlassButton("Vaciar ticket", variant=GlassButton.GHOST)
        clear.clicked.connect(self.clear_cart)
        cart_actions.addWidget(remove, 1)
        cart_actions.addWidget(clear, 1)
        ll.addLayout(cart_actions)

        body.addWidget(left, 3)

        # -----------------------------------------------------
        # DERECHA: CLIENTE + TICKET + COBRO
        # -----------------------------------------------------
        right = GlassCard(radius=22, shadow=True, tint="clear")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(18, 15, 18, 15)
        rl.setSpacing(9)

        summary_title = QLabel("VENTA ACTUAL")
        summary_title.setStyleSheet(
            "color:#6C4AB6;font-size:10px;font-weight:900;"
            "letter-spacing:1px;background:transparent;"
        )
        rl.addWidget(summary_title)

        client_box = GlassCard(radius=16, shadow=False, tint="soft")
        cb = QHBoxLayout(client_box)
        cb.setContentsMargins(12, 10, 12, 10)
        cb.setSpacing(9)

        client_text = QVBoxLayout()
        client_text.setSpacing(1)
        client_caption = QLabel("CLIENTE")
        client_caption.setStyleSheet(
            "color:#82778F;font-size:8px;font-weight:900;background:transparent;"
        )
        self.client_summary_label = QLabel("Cliente: Ocasional")
        self.client_summary_label.setStyleSheet(
            "color:#292532;font-size:12px;font-weight:800;background:transparent;"
        )
        client_text.addWidget(client_caption)
        client_text.addWidget(self.client_summary_label)
        cb.addLayout(client_text, 1)

        client_button = GlassButton("F2 · Cambiar", variant=GlassButton.GHOST)
        client_button.setMinimumWidth(100)
        client_button.clicked.connect(self.select_client)
        cb.addWidget(client_button)
        rl.addWidget(client_box)

        metrics = QHBoxLayout()
        metrics.setSpacing(8)

        subtotal_box = GlassCard(radius=14, shadow=False, tint="soft")
        sl = QVBoxLayout(subtotal_box)
        sl.setContentsMargins(11, 9, 11, 9)
        sl.setSpacing(1)
        sl.addWidget(QLabel("SUBTOTAL"))
        self.subtotal = QLabel("$ 0.00")
        self.subtotal.setStyleSheet(
            "color:#292532;font-size:18px;font-weight:900;background:transparent;"
        )
        sl.addWidget(self.subtotal)
        metrics.addWidget(subtotal_box, 1)

        count_box = GlassCard(radius=14, shadow=False, tint="soft")
        cl = QVBoxLayout(count_box)
        cl.setContentsMargins(11, 9, 11, 9)
        cl.setSpacing(1)
        cl.addWidget(QLabel("ARTÍCULOS"))
        self.item_count = QLabel("0")
        self.item_count.setStyleSheet(
            "color:#633FA0;font-size:18px;font-weight:900;background:transparent;"
        )
        cl.addWidget(self.item_count)
        metrics.addWidget(count_box, 1)
        rl.addLayout(metrics)

        # -----------------------------------------------------
        # TRES BOTONES DE TICKET
        # -----------------------------------------------------
        ticket_tools = GlassCard(radius=16, shadow=False, tint="soft")
        ttl = QVBoxLayout(ticket_tools)
        ttl.setContentsMargins(10, 9, 10, 9)
        ttl.setSpacing(7)

        ticket_caption = QLabel("TICKETS ABIERTOS")
        ticket_caption.setStyleSheet(
            "color:#82778F;font-size:8px;font-weight:900;background:transparent;"
        )
        ttl.addWidget(ticket_caption)

        ticket_buttons = QHBoxLayout()
        ticket_buttons.setSpacing(7)

        change = GlassButton("F5 · Cambiar", variant=GlassButton.SECONDARY)
        pending = GlassButton("F6 · Pendiente", variant=GlassButton.SECONDARY)
        delete_ticket = GlassButton("Eliminar", variant=GlassButton.GHOST)

        change.clicked.connect(self._visual_change_ticket)
        pending.clicked.connect(self._visual_park_ticket)
        delete_ticket.clicked.connect(self._visual_delete_ticket)

        ticket_buttons.addWidget(change, 1)
        ticket_buttons.addWidget(pending, 1)
        ticket_buttons.addWidget(delete_ticket, 1)
        ttl.addLayout(ticket_buttons)
        rl.addWidget(ticket_tools)

        note = GlassButton("F4 · Notas de venta", variant=GlassButton.GHOST)
        note.clicked.connect(self.edit_sale_notes)
        rl.addWidget(note)

        rl.addStretch(1)

        total_panel = GlassCard(radius=18, shadow=False, tint="soft")
        tl = QVBoxLayout(total_panel)
        tl.setContentsMargins(14, 12, 14, 12)
        tl.setSpacing(2)

        total_caption = QLabel("TOTAL A COBRAR")
        total_caption.setAlignment(Qt.AlignmentFlag.AlignRight)
        total_caption.setStyleSheet(
            "color:#82778F;font-size:9px;font-weight:900;"
            "letter-spacing:1px;background:transparent;"
        )
        tl.addWidget(total_caption)

        self.total = QLabel("$ 0.00")
        self.total.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.total.setStyleSheet(
            "color:#633FA0;font-size:40px;font-weight:900;background:transparent;"
        )
        tl.addWidget(self.total)
        rl.addWidget(total_panel)

        charge = StarChargeButton("F12 · COBRAR")
        charge.clicked.connect(self.open_checkout)
        rl.addWidget(charge)

        # -----------------------------------------------------
        # VENTAS / DEVOLUCIONES
        # -----------------------------------------------------
        sales = GlassButton(
            "Ventas del día y devoluciones",
            variant=GlassButton.SECONDARY,
        )
        sales.setMinimumHeight(42)
        sales.clicked.connect(self.open_ticket_history)
        rl.addWidget(sales)

        reprint = GlassButton(
            "Reimprimir último ticket",
            variant=GlassButton.GHOST,
        )
        reprint.setMinimumHeight(38)
        reprint.clicked.connect(self._visual_reprint)
        rl.addWidget(reprint)

        footer_hint = QLabel(
            "F12 cobrar · DEL borrar · + / − cantidad · ESC quitar foco"
        )
        footer_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer_hint.setStyleSheet(
            "color:#887C94;font-size:9px;background:transparent;"
        )
        rl.addWidget(footer_hint)

        body.addWidget(right, 1)
        root.addLayout(body, 1)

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
            "background:rgba(147,103,207,38);"
            "color:#292532;"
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
        QShortcut(QKeySequence("F4"), self, activated=self.edit_sale_notes)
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
        QShortcut(QKeySequence("Ctrl+Delete"), self, activated=self._visual_delete_ticket)
        QShortcut(QKeySequence("Escape"), self, activated=self.clear_search_focus)
        QShortcut(QKeySequence("+"), self, activated=lambda: self.change_selected_quantity(1))
        QShortcut(QKeySequence("-"), self, activated=lambda: self.change_selected_quantity(-1))

    def _visual_message(self, title, message):
        GlassMessageBox.information(self, title, message)

    def _visual_products(self):
        self._visual_message("F3 · Productos", "Espacio visual preparado para el catálogo y alta de productos.")

    def _visual_inventory(self):
        self._visual_message("F4 · Inventario", "Espacio visual preparado para la gestión completa de inventario.")

    def _visual_change_ticket(self):
        self._visual_message("F5 · Cambiar", "Aquí se intercambiará entre los tickets abiertos.")

    def _visual_park_ticket(self):
        self._visual_message("F6 · Pendiente", "Aquí se guardará el ticket actual sin perder lo que ya tiene cargado.")

    def _visual_cash_in(self):
        self._visual_message("F7 · Entradas", "Aquí se registrarán entradas de efectivo de caja.")

    def _visual_cash_out(self):
        self._visual_message("F8 · Salidas", "Aquí se registrarán salidas de efectivo de caja.")

    def _visual_wholesale(self):
        self._visual_message("F11 · Mayoreo", "Aquí se aplicarán los precios de mayoreo configurados en Productos.")

    def _visual_delete_ticket(self):
        self._visual_message("Eliminar ticket", "Aquí aparecerá la confirmación antes de eliminar un ticket pendiente.")

    def _visual_reprint(self):
        self._visual_message("Reimprimir último ticket", "Aquí se reimprimirá el último ticket cerrado.")
    def edit_sale_notes(self):
        from PySide6.QtWidgets import QInputDialog

        value, ok = QInputDialog.getText(
            self,
            "Notas de la venta",
            "Nota para el ticket:",
            QLineEdit.EchoMode.Normal,
            self.sale_notes,
        )
        if ok:
            self.sale_notes = value.strip()

    def open_common_product(self):
        GlassMessageBox.information(
            self,
            "Producto común",
            "Este espacio queda preparado para vender un producto que no esté "
            "registrado en el catálogo. La captura completa se habilitará en "
            "el siguiente bloque del POS Normal.",
        )

    def refresh_products(self):
        self.product_list.clear()
        needle = self.search.text().strip().lower()
        items = get_inventory_items(active_only=True)
        if needle:
            items = [
                item for item in items
                if needle in item.name.lower() or needle in item.sku.lower()
            ]
        for item in items[:100]:
            row = QListWidgetItem(
                f"{item.sku or '—'}  ·  {item.name}  ·  $ {item.sale_price:,.2f}  ·  {item.stock:g}"
            )
            row.setData(Qt.ItemDataRole.UserRole, item.id)
            self.product_list.addItem(row)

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
            self.refresh_products()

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
                if line["quantity"] + 1 > item.stock:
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
                item.name,
                f"{line['quantity']:g}",
                f"$ {item.sale_price:,.2f}",
                f"$ {amount:,.2f}",
                "",
            ]
            for col, value in enumerate(values):
                self.cart_table.setItem(row, col, QTableWidgetItem(value))
        total_units = sum(line["quantity"] for line in self.cart)
        self.item_count.setText(
            f"{total_units:g} producto{'s' if total_units != 1 else ''}"
        )
        self.subtotal.setText(f"$ {total:,.2f}")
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
        elif new_qty <= item.stock:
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
            self.header_client_label.setText(dialog.client_name)\n            self.client_summary_label.setText(dialog.client_name)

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
        dialog = NormalReturnDialog(self, user=self.user)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.refresh_products()

    def open_ticket_history(self):
        TicketHistoryDialog(self).exec()

    def open_checkout(self):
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
            self.sale_notes = ""
            self.header_client_label.setText("Cliente: Ocasional")\n            self.client_summary_label.setText("Cliente: Ocasional")
            self.refresh_products()


class ClientSelectDialog(GlassDialog):
    def __init__(self, parent=None):
        super().__init__(parent, "Seleccionar cliente")
        self.client_id = None
        self.client_name = "Cliente: Ocasional"
        self.resize(620, 520)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 20)
        root.setSpacing(9)

        title = QLabel("Cliente de la venta")
        title.setStyleSheet("color:#292532;font-size:22px;font-weight:800;")
        root.addWidget(title)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Nombre, teléfono, WhatsApp o correo")
        self.search.textChanged.connect(self.refresh)
        root.addWidget(self.search)

        self.list = QListWidget()
        self.list.itemDoubleClicked.connect(lambda _item: self.accept_selected())
        root.addWidget(self.list, 1)

        footer = QHBoxLayout()
        clear = GlassButton("Cliente ocasional", variant=GlassButton.SECONDARY)
        clear.clicked.connect(self.clear_client)
        footer.addWidget(clear)
        footer.addStretch()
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
        for client in search_clients(self.search.text()):
            item = QListWidgetItem(f"{client.name}  ·  {client.phone or 'sin teléfono'}")
            item.setData(Qt.ItemDataRole.UserRole, client.id)
            self.list.addItem(item)

    def accept_selected(self):
        item = self.list.currentItem()
        if item is None:
            return
        self.client_id = int(item.data(Qt.ItemDataRole.UserRole))
        self.client_name = f"Cliente: {item.text().split('  ·  ')[0]}"
        self.accept()

    def clear_client(self):
        self.client_id = None
        self.client_name = "Cliente: Ocasional"
        self.accept()
