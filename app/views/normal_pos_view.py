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
        root.setContentsMargins(24, 18, 24, 18)
        root.setSpacing(10)

        # =====================================================
        # ACCIONES PRINCIPALES DEL POS
        # No desperdiciamos el espacio con un encabezado.
        # =====================================================
        config_card = GlassCard(radius=22, shadow=True, tint="clear")
        config = QVBoxLayout(config_card)
        config.setContentsMargins(14, 12, 14, 12)
        config.setSpacing(8)

        config_title = QLabel("POS")
        config_title.setStyleSheet(
            "color:#6C4AB6;font-size:10px;font-weight:900;"
            "letter-spacing:1px;background:transparent;"
        )
        config.addWidget(config_title)

        top_row = QHBoxLayout()
        top_row.setSpacing(7)
        top_actions = [
            ("F2 · Clientes", self.select_client),
            ("F3 · Productos", self._visual_products),
            ("F4 · Inventario", self._visual_inventory),
            ("Reportes", lambda: self._visual_message(
                "Reportes", "Espacio visual preparado para reportes del POS."
            )),
        ]
        for label, handler in top_actions:
            button = GlassButton(label, variant=GlassButton.SECONDARY)
            button.setMinimumHeight(40)
            button.clicked.connect(handler)
            top_row.addWidget(button, 1)
        config.addLayout(top_row)

        second_row = QHBoxLayout()
        second_row.setSpacing(7)
        secondary_actions = [
            ("F7 · Entradas", self._visual_cash_in),
            ("F8 · Salidas", self._visual_cash_out),
            ("F9 · Verificador", self.open_verifier),
            ("F10 · Buscar", self.open_product_search),
            ("F11 · Mayoreo", self._visual_wholesale),
            ("Ctrl+P · Producto común", self.open_common_product),
        ]
        for label, handler in secondary_actions:
            button = GlassButton(label, variant=GlassButton.GHOST)
            button.setMinimumHeight(38)
            button.clicked.connect(handler)
            second_row.addWidget(button, 1)
        config.addLayout(second_row)

        root.addWidget(config_card)

        # =====================================================
        # CUERPO
        # IZQUIERDA = catálogo + ticket
        # DERECHA = únicamente total + cobrar
        # =====================================================
        body = QHBoxLayout()
        body.setSpacing(12)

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
            "F10 · Buscar por nombre, SKU o código de barras"
        )
        self.search.returnPressed.connect(self.add_search_product)
        search_row.addWidget(self.search, 1)

        find = GlassButton("Buscar", variant=GlassButton.SECONDARY)
        find.setMinimumWidth(100)
        find.clicked.connect(self.open_product_search)
        search_row.addWidget(find)
        ll.addLayout(search_row)

        self.product_list = QListWidget()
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

        article_delete = GlassButton("DEL · Eliminar", variant=GlassButton.GHOST)
        article_delete.setMinimumHeight(36)
        article_delete.clicked.connect(self.remove_selected)
        ticket_header.addWidget(article_delete)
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

        notes_caption = QLabel("NOTAS DE LA VENTA")
        notes_caption.setStyleSheet(
            "color:#82778F;font-size:8px;font-weight:900;"
            "letter-spacing:1px;background:transparent;"
        )
        ll.addWidget(notes_caption)

        self.notes_input = QLineEdit()
        self.notes_input.setPlaceholderText(
            "Escribe una nota para el ticket (se guarda al cobrar)"
        )
        self.notes_input.textChanged.connect(
            lambda value: setattr(self, "sale_notes", value)
        )
        ll.addWidget(self.notes_input)

        # -----------------------------------------------------
        # TICKETS PENDIENTES, ESQUINA INFERIOR IZQUIERDA
        # -----------------------------------------------------
        bottom_left = QHBoxLayout()
        bottom_left.setSpacing(8)

        change = GlassButton("F5 · Cambiar", variant=GlassButton.SECONDARY)
        pending = GlassButton("F6 · Pendiente", variant=GlassButton.SECONDARY)
        delete_ticket = GlassButton("Eliminar", variant=GlassButton.DANGER)

        change.clicked.connect(self._visual_change_ticket)
        pending.clicked.connect(self._visual_park_ticket)
        delete_ticket.clicked.connect(self._visual_delete_ticket)

        bottom_left.addWidget(change)
        bottom_left.addWidget(pending)
        bottom_left.addWidget(delete_ticket)
        bottom_left.addStretch(1)
        ll.addLayout(bottom_left)

        body.addWidget(left, 3)

        # -----------------------------------------------------
        # DERECHA: SOLO TOTAL + F12
        # -----------------------------------------------------
        right = GlassCard(radius=22, shadow=True, tint="clear")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(18, 18, 18, 18)
        rl.setSpacing(12)

        total_caption = QLabel("TOTAL A COBRAR")
        total_caption.setAlignment(Qt.AlignmentFlag.AlignCenter)
        total_caption.setStyleSheet(
            "color:#82778F;font-size:10px;font-weight:900;"
            "letter-spacing:1px;background:transparent;"
        )
        rl.addWidget(total_caption)

        self.total = QLabel("$ 0.00")
        self.total.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.total.setStyleSheet(
            "color:#633FA0;font-size:48px;font-weight:900;background:transparent;"
        )
        rl.addWidget(self.total)

        rl.addStretch(1)

        charge = StarChargeButton("F12 · COBRAR")
        charge.setMinimumHeight(74)
        charge.clicked.connect(self.open_checkout)
        rl.addWidget(charge)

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
        QShortcut(QKeySequence("F4"), self, activated=self._visual_inventory)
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
            self.header_client_label.setText(dialog.client_name)
            self.client_summary_label.setText(dialog.client_name)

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
            self.header_client_label.setText("Cliente: Ocasional")
            self.client_summary_label.setText("Cliente: Ocasional")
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
