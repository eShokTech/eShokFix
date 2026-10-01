from PySide6.QtCore import Qt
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
from PySide6.QtGui import QShortcut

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


class NormalPOSView(QWidget):
    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user
        self.cart = []
        self.client_id = None
        self._build_ui()
        self._install_shortcuts()
        self.refresh_products()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(12)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title = QLabel("POS")
        title.setStyleSheet("color:#292532;font-size:26px;font-weight:800;")
        subtitle = QLabel("Venta directa de productos · sin expediente de reparación")
        subtitle.setStyleSheet("color:#756A85;font-size:12px;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        self.client_label = QLabel("Cliente: Ocasional")
        self.client_label.setStyleSheet("color:#6C4AB6;font-size:12px;font-weight:800;")
        header.addWidget(self.client_label)
        root.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(12)

        left = GlassCard(radius=20, shadow=True, tint="soft")
        ll = QVBoxLayout(left)
        ll.setContentsMargins(16, 14, 16, 14)
        ll.setSpacing(8)

        search_row = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText("Código / SKU / nombre · ENTER agrega")
        self.search.returnPressed.connect(self.add_search_product)
        search_row.addWidget(self.search, 1)
        find = GlassButton("Buscar", variant=GlassButton.SECONDARY)
        find.clicked.connect(self.open_product_search)
        search_row.addWidget(find)
        ll.addLayout(search_row)

        self.product_list = QListWidget()
        self.product_list.itemDoubleClicked.connect(self.add_list_product)
        ll.addWidget(self.product_list, 1)

        self.cart_table = QTableWidget(0, 5)
        self.cart_table.setHorizontalHeaderLabels(
            ["PRODUCTO", "CANT.", "PRECIO", "IMPORTE", ""]
        )
        self.cart_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.cart_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.cart_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        ll.addWidget(self.cart_table, 2)

        body.addWidget(left, 3)

        right = GlassCard(radius=20, shadow=True, tint="clear")
        rl = QVBoxLayout(right)
        rl.setContentsMargins(18, 16, 18, 16)
        rl.setSpacing(10)

        section = QLabel("Venta")
        section.setStyleSheet("color:#6C4AB6;font-size:18px;font-weight:800;")
        rl.addWidget(section)

        self.subtotal = QLabel("$ 0.00")
        self.subtotal.setStyleSheet("color:#292532;font-size:18px;font-weight:800;")
        rl.addWidget(QLabel("SUBTOTAL"))
        rl.addWidget(self.subtotal)

        client_btn = GlassButton("F7 · Cliente", variant=GlassButton.SECONDARY)
        client_btn.clicked.connect(self.select_client)
        rl.addWidget(client_btn)

        clear = GlassButton("Ctrl+Delete · Vaciar", variant=GlassButton.GHOST)
        clear.clicked.connect(self.clear_cart)
        rl.addWidget(clear)

        cuts = GlassButton("Ctrl+F2 · Caja / cortes", variant=GlassButton.GHOST)
        cuts.clicked.connect(self.open_cash_cuts)
        rl.addWidget(cuts)

        returns = GlassButton("Devoluciones", variant=GlassButton.GHOST)
        returns.clicked.connect(self.open_returns)
        rl.addWidget(returns)

        history = GlassButton("Historial de tickets", variant=GlassButton.GHOST)
        history.clicked.connect(self.open_ticket_history)
        rl.addWidget(history)

        rl.addStretch()

        self.total = QLabel("$ 0.00")
        self.total.setStyleSheet("color:#6C4AB6;font-size:38px;font-weight:900;")
        self.total.setAlignment(Qt.AlignmentFlag.AlignRight)
        rl.addWidget(QLabel("TOTAL"))
        rl.addWidget(self.total)

        charge = GlassButton("F12 · COBRAR", variant=GlassButton.PRIMARY)
        charge.setMinimumHeight(52)
        charge.clicked.connect(self.open_checkout)
        rl.addWidget(charge)

        hint = QLabel(
            "F9 Verificador · F10 Buscar · F7 Cliente · DEL Eliminar · F12 Cobrar"
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color:#887C94;font-size:11px;")
        rl.addWidget(hint)

        body.addWidget(right, 1)
        root.addLayout(body, 1)

    def _install_shortcuts(self):
        QShortcut(QKeySequence("F9"), self, activated=self.open_verifier)
        QShortcut(QKeySequence("F10"), self, activated=self.open_product_search)
        QShortcut(QKeySequence("F12"), self, activated=self.open_checkout)
        QShortcut(QKeySequence("F7"), self, activated=self.select_client)
        QShortcut(QKeySequence("Ctrl+Delete"), self, activated=self.clear_cart)
        QShortcut(QKeySequence("Delete"), self, activated=self.remove_selected)
        QShortcut(QKeySequence("Escape"), self, activated=self.clear_search_focus)
        QShortcut(QKeySequence("Ctrl+F2"), self, activated=self.open_cash_cuts)
        QShortcut(QKeySequence("+"), self, activated=lambda: self.change_selected_quantity(1))
        QShortcut(QKeySequence("-"), self, activated=lambda: self.change_selected_quantity(-1))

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
            self.client_label.setText(dialog.client_name)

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
            self.client_label.setText("Cliente: Ocasional")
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
