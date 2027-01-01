from __future__ import annotations

import sys
from typing import Any, ClassVar

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressDialog,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from eshokfix_pc.domain.workflow import STATUSES, label
from eshokfix_pc.enterprise_licensing import (
    EnterpriseLicenseError,
    EnterpriseLicenseManager,
)
from eshokfix_pc.services.workshop import WorkshopService
from eshokfix_pc.storage.database import Database
from eshokfix_pc.sync.service import LecturaSyncService


class RecordDialog(QDialog):
    def __init__(self, title: str, fields: list[tuple[str, str, str]], parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(480)
        self.inputs: dict[str, QWidget] = {}
        layout = QVBoxLayout(self)
        form = QFormLayout()
        for key, caption, kind in fields:
            if kind == "memo":
                widget = QTextEdit()
                widget.setFixedHeight(76)
            elif kind == "number":
                widget = QDoubleSpinBox()
                widget.setRange(0, 999999999)
                widget.setDecimals(2)
            elif kind == "integer":
                widget = QSpinBox()
                widget.setRange(0, 3650)
            else:
                widget = QLineEdit()
                if kind == "required":
                    widget.setPlaceholderText("Obligatorio")
            self.inputs[key] = widget
            form.addRow(caption, widget)
        layout.addLayout(form)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Save
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, widget in self.inputs.items():
            if isinstance(widget, QTextEdit):
                result[key] = widget.toPlainText().strip()
            elif isinstance(widget, (QDoubleSpinBox, QSpinBox)):
                result[key] = widget.value()
            elif isinstance(widget, QLineEdit):
                result[key] = widget.text().strip()
        return result


class LicenseDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Activación empresarial eShokFix")
        self.setMinimumWidth(520)
        self.manager: EnterpriseLicenseManager | None = None
        initial_manager = EnterpriseLicenseManager()
        initial_url = initial_manager.gateway_url
        initial_manager.close()

        layout = QVBoxLayout(self)
        title = QLabel("Activar eShokFix en este equipo")
        title.setObjectName("pageTitle")
        info = QLabel(
            "La licencia empresarial se administra desde eShok App Manager. "
            "Puedes registrar esta PC como equipo principal o solicitar acceso "
            "como dispositivo secundario de una empresa existente."
        )
        info.setWordWrap(True)

        self.mode = QComboBox()
        self.mode.addItem("Este es el dispositivo principal", "primary")
        self.mode.addItem("Unirme a una empresa existente", "secondary")
        self.server = QLineEdit(initial_url)
        self.license_key = QLineEdit()
        self.license_key.setPlaceholderText("ESHK-XXXX-XXXX-XXXX-XXXX")
        self.branch = QLineEdit("Sucursal principal")
        self.device = QLineEdit("eShokFix Desktop")
        self.pin = QLineEdit()
        self.pin.setMaxLength(6)
        self.pin.setEchoMode(QLineEdit.EchoMode.Password)

        form = QFormLayout()
        form.addRow("Tipo de dispositivo", self.mode)
        form.addRow("Gateway HTTPS App Manager", self.server)
        form.addRow("Clave empresarial", self.license_key)
        form.addRow("Sucursal", self.branch)
        form.addRow("Nombre del equipo", self.device)
        form.addRow("PIN de aprobación", self.pin)
        self.mode.currentIndexChanged.connect(
            lambda _index: self.pin.setEnabled(self.mode.currentData() == "primary")
        )
        self.feedback = QLabel("")
        self.feedback.setWordWrap(True)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Ok
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Verificar y activar")
        buttons.accepted.connect(self.activate)
        buttons.rejected.connect(self.reject)

        layout.addWidget(title)
        layout.addWidget(info)
        layout.addLayout(form)
        layout.addWidget(self.feedback)
        layout.addWidget(buttons)

    def activate(self) -> None:
        manager: EnterpriseLicenseManager | None = None
        try:
            manager = EnterpriseLicenseManager(self.server.text().strip())
            if self.mode.currentData() == "primary":
                manager.activate_primary(
                    self.license_key.text(),
                    self.branch.text(),
                    self.device.text(),
                    self.pin.text(),
                )
            else:
                progress = QProgressDialog(
                    "Enviando solicitud de acceso…", "Cancelar", 0, 0, self
                )
                progress.setWindowTitle("Aprobación de dispositivo")
                progress.setWindowModality(Qt.WindowModality.WindowModal)
                progress.show()
                QApplication.processEvents()
                try:
                    manager.request_secondary_access(
                        self.license_key.text(),
                        self.branch.text(),
                        self.device.text(),
                        on_progress=lambda message: (
                            progress.setLabelText(message),
                            QApplication.processEvents(),
                        ),
                        is_cancelled=progress.wasCanceled,
                    )
                finally:
                    progress.close()
            self.manager = manager
            self.feedback.setText("Dispositivo autorizado por App Manager.")
            self.accept()
        except (EnterpriseLicenseError, ValueError, RuntimeError) as error:
            if manager is not None:
                manager.close()
            self.feedback.setText(str(error))


class DataPage(QWidget):
    def __init__(
        self,
        service: WorkshopService,
        table: str,
        title: str,
        columns: list[tuple[str, str]],
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.service = service
        self.table = table
        self.columns = columns
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 22, 26, 22)

        head = QHBoxLayout()
        heading = QLabel(title)
        heading.setObjectName("pageTitle")
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar...")
        self.search.setMaximumWidth(300)
        self.search.textChanged.connect(self.refresh)
        self.add_button = QPushButton("+ Nuevo")
        self.add_button.setObjectName("primary")
        self.add_button.clicked.connect(self.create_record)
        if self.table == 'cash_movements':
            cut_button = QPushButton('Cerrar corte')
            cut_button.clicked.connect(self.close_cash_cut)
            head.addWidget(cut_button)
        head.addWidget(heading)
        head.addStretch(1)
        head.addWidget(self.search)
        head.addWidget(self.add_button)
        root.addLayout(head)

        self.table_widget = QTableWidget(0, len(columns))
        self.table_widget.setHorizontalHeaderLabels([caption for _, caption in columns])
        self.table_widget.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.table_widget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table_widget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table_widget.verticalHeader().setVisible(False)
        root.addWidget(self.table_widget)
        if self.table == 'service_orders':
            self.table_widget.cellDoubleClicked.connect(self.change_order_status)
        self.refresh()

    def refresh(self) -> None:
        rows = self.service.list_rows(self.table, self.search.text())
        self.table_widget.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column_index, (field, _caption) in enumerate(self.columns):
                value = row.get(field, "")
                if field == "status":
                    value = label(str(value))
                if isinstance(value, float):
                    value = f"{value:,.2f}"
                item = QTableWidgetItem("" if value is None else str(value))
                item.setData(Qt.ItemDataRole.UserRole, row.get("id"))
                self.table_widget.setItem(row_index, column_index, item)

    def close_cash_cut(self) -> None:
        counted, accepted = QInputDialog.getDouble(self, 'Corte de caja', 'Efectivo contado:', 0, 0, 999999999, 2)
        if not accepted:
            return
        notes, accepted = QInputDialog.getText(self, 'Notas del corte', 'Observaciones:')
        if not accepted:
            return
        try:
            self.service.close_cash_cut(counted, notes)
            self.refresh()
            QMessageBox.information(self, 'Corte guardado', 'El corte de caja quedó registrado y en cola de sincronización.')
        except (ValueError, RuntimeError) as error:
            QMessageBox.warning(self, 'No se pudo cerrar el corte', str(error))
    def change_order_status(self, row: int, _column: int) -> None:
        item = self.table_widget.item(row, 0)
        if item is None:
            return
        order_id = item.data(Qt.ItemDataRole.UserRole)
        current = self.table_widget.item(row, 1)
        current_status = current.text() if current else ''
        options = [status for status in STATUSES if label(status) != current_status]
        selected, accepted = QInputDialog.getItem(self, 'Actualizar estado', 'Nuevo estado de la orden:', options, 0, False)
        if not accepted:
            return
        try:
            self.service.transition_order(str(order_id), selected, description='Cambio de estado desde escritorio')
            self.refresh()
        except (ValueError, RuntimeError) as error:
            QMessageBox.warning(self, 'No se pudo cambiar el estado', str(error))
    def create_record(self) -> None:
        try:
            if self.table == "clients":
                dialog = RecordDialog(
                    "Nuevo cliente",
                    [
                        ("name", "Nombre completo", "required"),
                        ("phone", "Teléfono", "text"),
                        ("whatsapp", "WhatsApp", "text"),
                        ("email", "Correo", "text"),
                        ("address", "Dirección", "text"),
                        ("notes", "Notas", "memo"),
                    ],
                    self,
                )
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self.service.create_client(dialog.values())
            elif self.table == "suppliers":
                dialog = RecordDialog(
                    "Nuevo proveedor",
                    [
                        ("name", "Nombre / Razón social", "required"),
                        ("phone", "Teléfono", "text"),
                        ("whatsapp", "WhatsApp", "text"),
                        ("email", "Correo", "text"),
                        ("address", "Dirección", "text"),
                        ("notes", "Notas", "memo"),
                    ],
                    self,
                )
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self.service.create_supplier(dialog.values())
            elif self.table == "purchases":
                suppliers = self.service.list_rows("suppliers")
                products = self.service.list_rows("inventory_items")
                if not suppliers or not products:
                    QMessageBox.warning(
                        self, "Faltan datos",
                        "Registra un proveedor y un producto antes de capturar una compra.",
                    )
                    return
                dialog = QDialog(self)
                dialog.setWindowTitle("Registrar compra y entrada de inventario")
                form = QFormLayout(dialog)
                supplier = QComboBox()
                product = QComboBox()
                for row in suppliers:
                    supplier.addItem(str(row["name"]), row["id"])
                for row in products:
                    product.addItem(str(row["name"]), row["id"])
                quantity = QDoubleSpinBox()
                quantity.setRange(0.01, 999999)
                quantity.setValue(1)
                quantity.setDecimals(2)
                cost = QDoubleSpinBox()
                cost.setRange(0, 999999)
                cost.setDecimals(2)
                payment = QComboBox()
                payment.addItems(["PENDIENTE", "EFECTIVO", "TARJETA", "TRANSFERENCIA"])
                notes = QLineEdit()
                form.addRow("Proveedor", supplier)
                form.addRow("Producto", product)
                form.addRow("Cantidad", quantity)
                form.addRow("Costo unitario", cost)
                form.addRow("Pago", payment)
                form.addRow("Notas", notes)
                buttons = QDialogButtonBox(
                    QDialogButtonBox.StandardButton.Cancel
                    | QDialogButtonBox.StandardButton.Save
                )
                buttons.accepted.connect(dialog.accept)
                buttons.rejected.connect(dialog.reject)
                form.addRow(buttons)
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self.service.create_purchase(
                        str(supplier.currentData()),
                        str(product.currentData()),
                        quantity.value(),
                        cost.value(),
                        payment.currentText(),
                        notes.text().strip(),
                    )
            elif self.table == "inventory_items":
                dialog = RecordDialog(
                    "Nuevo producto / refacción",
                    [
                        ("sku", "SKU / Código", "text"),
                        ("name", "Nombre", "required"),
                        ("category", "Categoría", "text"),
                        ("stock", "Existencia inicial", "number"),
                        ("min_stock", "Stock mínimo", "number"),
                        ("cost", "Costo", "number"),
                        ("price", "Precio público", "number"),
                        ("wholesale_price", "Precio mayoreo", "number"),
                        ("location", "Ubicación", "text"),
                    ],
                    self,
                )
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self.service.create_inventory_item(dialog.values())
            elif self.table == "sales":
                products = self.service.list_rows("inventory_items")
                if not products:
                    QMessageBox.warning(
                        self, "Inventario vacío",
                        "Registra productos antes de realizar una venta.",
                    )
                    return
                dialog = QDialog(self)
                dialog.setWindowTitle("Venta rápida")
                dialog.setMinimumWidth(480)
                form = QFormLayout(dialog)
                product = QComboBox()
                for row in products:
                    product.addItem(
                        f"{row['name']} · Stock {row['stock']} · $ {row['price']}",
                        row["id"],
                    )
                quantity = QDoubleSpinBox()
                quantity.setRange(0.01, 99999)
                quantity.setValue(1)
                quantity.setDecimals(2)
                price = QDoubleSpinBox()
                price.setRange(0, 999999)
                price.setDecimals(2)
                price.setValue(float(products[0].get("price") or 0))
                product.currentIndexChanged.connect(
                    lambda index: price.setValue(float(products[index].get("price") or 0))
                    if index >= 0 else None
                )
                payment = QComboBox()
                payment.addItems(["EFECTIVO", "TARJETA", "TRANSFERENCIA", "OTRO"])
                discount = QDoubleSpinBox()
                discount.setRange(0, 999999)
                discount.setDecimals(2)
                notes = QLineEdit()
                form.addRow("Producto", product)
                form.addRow("Cantidad", quantity)
                form.addRow("Precio unitario", price)
                form.addRow("Forma de pago", payment)
                form.addRow("Descuento", discount)
                form.addRow("Notas", notes)
                buttons = QDialogButtonBox(
                    QDialogButtonBox.StandardButton.Cancel
                    | QDialogButtonBox.StandardButton.Save
                )
                buttons.accepted.connect(dialog.accept)
                buttons.rejected.connect(dialog.reject)
                form.addRow(buttons)
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self.service.create_sale(
                        str(product.currentData()),
                        quantity.value(),
                        price.value(),
                        payment.currentText(),
                        discount.value(),
                        notes.text().strip(),
                    )
            elif self.table == "cash_movements":
                dialog = RecordDialog(
                    "Movimiento de caja",
                    [
                        ("concept", "Concepto", "required"),
                        ("amount", "Importe", "number"),
                        ("reference", "Referencia", "text"),
                        ("movement_type", "Tipo (IN / OUT)", "text"),
                    ],
                    self,
                )
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    values = dialog.values()
                    self.service.add_cash_movement(
                        values.get("movement_type", "IN").strip().upper() != "OUT",
                        values["amount"],
                        values["concept"],
                        values["reference"],
                    )
            elif self.table == "service_orders":
                clients = self.service.list_rows("clients")
                if not clients:
                    QMessageBox.warning(
                        self, "Falta un cliente",
                        "Primero registra al cliente para abrir su orden.",
                    )
                    return
                dialog = QDialog(self)
                dialog.setWindowTitle("Nueva orden de servicio")
                dialog.setMinimumWidth(520)
                form = QFormLayout(dialog)
                client = QComboBox()
                for row in clients:
                    client.addItem(
                        f"{row['name']} · {row.get('phone') or 'Sin teléfono'}",
                        row["id"],
                    )
                failure = QTextEdit()
                failure.setPlaceholderText("Describe la falla reportada por el cliente")
                failure.setFixedHeight(90)
                technician = QLineEdit()
                labor = QDoubleSpinBox()
                labor.setRange(0, 999999)
                labor.setDecimals(2)
                deposit = QDoubleSpinBox()
                deposit.setRange(0, 999999)
                deposit.setDecimals(2)
                notes = QTextEdit()
                notes.setFixedHeight(65)
                form.addRow("Cliente", client)
                form.addRow("Falla reportada", failure)
                form.addRow("Técnico", technician)
                form.addRow("Mano de obra", labor)
                form.addRow("Anticipo", deposit)
                form.addRow("Notas", notes)
                buttons = QDialogButtonBox(
                    QDialogButtonBox.StandardButton.Cancel
                    | QDialogButtonBox.StandardButton.Save
                )
                buttons.accepted.connect(dialog.accept)
                buttons.rejected.connect(dialog.reject)
                form.addRow(buttons)
                if dialog.exec() == QDialog.DialogCode.Accepted:
                    self.service.create_order(
                        {
                            "client_id": client.currentData(),
                            "failure_description": failure.toPlainText().strip(),
                            "technician": technician.text().strip(),
                            "labor": labor.value(),
                            "total": labor.value(),
                            "deposit": deposit.value(),
                            "paid": deposit.value(),
                            "notes": notes.toPlainText().strip(),
                        }
                    )
            else:
                QMessageBox.information(
                    self, "Módulo",
                    "Este flujo todavía está en implementación.",
                )
                return
            self.refresh()
        except (ValueError, KeyError, TypeError, RuntimeError) as error:
            QMessageBox.critical(self, "No se pudo guardar", str(error))


class DashboardPage(QWidget):
    def __init__(self, service: WorkshopService, parent=None) -> None:
        super().__init__(parent)
        self.service = service
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(28, 24, 28, 24)
        self.refresh()

    def refresh(self) -> None:
        while self.root.count():
            item = self.root.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        data = self.service.dashboard()
        title = QLabel("Resumen del taller")
        title.setObjectName("pageTitle")
        self.root.addWidget(title)
        subtitle = QLabel("Actividad y operación en este equipo")
        subtitle.setObjectName("muted")
        self.root.addWidget(subtitle)
        metrics = QHBoxLayout()
        values = [
            ("Órdenes activas", data["orders_active"]),
            ("Listas para entregar", data["orders_ready"]),
            ("Clientes", data["clients"]),
            ("Productos con stock bajo", data["low_stock"]),
            ("Ventas de hoy", f"$ {data['sales_today']:,.2f}"),
        ]
        for caption, value in values:
            card = QFrame()
            card.setObjectName("metric")
            box = QVBoxLayout(card)
            number = QLabel(str(value))
            number.setObjectName("metricValue")
            name = QLabel(caption)
            name.setObjectName("muted")
            box.addWidget(number)
            box.addWidget(name)
            metrics.addWidget(card)
        self.root.addLayout(metrics)
        recent_title = QLabel("Órdenes recientes")
        recent_title.setObjectName("sectionTitle")
        self.root.addWidget(recent_title)
        table = QTableWidget(0, 4)
        table.setHorizontalHeaderLabels(["Folio", "Cliente", "Falla", "Estado"])
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        recent = data["recent"]
        table.setRowCount(len(recent))
        for index, row in enumerate(recent):
            for column, key in enumerate(
                ["folio", "client", "failure_description", "status"]
            ):
                value = label(str(row[key])) if key == "status" else str(row[key])
                table.setItem(index, column, QTableWidgetItem(value))
        self.root.addWidget(table)
        self.root.addStretch(1)


class SyncPage(QWidget):
    def __init__(
        self,
        database: Database,
        license_manager: EnterpriseLicenseManager,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.sync_service = LecturaSyncService(database, license_manager)
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 24)
        title = QLabel("Licencia y sincronización")
        title.setObjectName("pageTitle")
        description = QLabel(
            "Conexión empresarial con eShok App Manager y Lectura eShok. "
            "Los cambios locales se conservan en la cola hasta recibir confirmación."
        )
        description.setWordWrap(True)
        self.status = QLabel("Preparado para sincronizar.")
        self.status.setWordWrap(True)
        self.status.setObjectName("muted")
        self.sync_button = QPushButton("Sincronizar ahora")
        self.sync_button.setObjectName("primary")
        self.sync_button.clicked.connect(self.run_sync)
        root.addWidget(title)
        root.addWidget(description)
        root.addSpacing(12)
        root.addWidget(self.sync_button, alignment=Qt.AlignmentFlag.AlignLeft)
        root.addWidget(self.status)
        root.addStretch(1)

    def run_sync(self) -> None:
        self.sync_button.setEnabled(False)
        self.status.setText("Sincronizando operaciones con Lectura eShok…")
        QApplication.processEvents()
        try:
            result = self.sync_service.sync_now()
            self.status.setText(
                f"Enviadas: {result['pushed']} · Recibidas: {result['pulled']} · "
                f"Conflictos: {result['conflicts']} · Errores: {result['failed']}"
            )
            QMessageBox.information(self, "Sincronización", self.status.text())
        except (EnterpriseLicenseError, ValueError, RuntimeError) as error:
            self.status.setText("No se pudo completar la sincronización: " + str(error))
            QMessageBox.warning(self, "Sincronización", str(error))
        finally:
            self.sync_button.setEnabled(True)


class EShokFixWindow(QMainWindow):
    NAV: ClassVar[list[tuple[str, str]]] = [
        ("Inicio", "dashboard"),
        ("Órdenes de servicio", "orders"),
        ("Clientes", "clients"),
        ("Proveedores", "suppliers"),
        ("Inventario y refacciones", "inventory"),
        ("Compras", "purchases"),
        ("Punto de venta", "sales"),
        ("Caja y cortes", "cash"),
        ("Garantías", "warranties"),
        ("Reportes", "reports"),
        ("Usuarios y permisos", "users"),
        ("Configuración", "settings"),
        ("Licencia y sincronización", "sync"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("eShokFix | Taller")
        self.resize(1500, 940)
        self.setMinimumSize(1120, 720)

        self.license_manager = EnterpriseLicenseManager()
        allowed, reason, self.license_state = self.license_manager.authorization()
        if self.license_state is not None:
            try:
                self.license_state = self.license_manager.verify_online()
            except EnterpriseLicenseError:
                # A network outage preserves an unexpired signed lease.
                pass
            allowed, reason, self.license_state = self.license_manager.authorization()

        if not allowed:
            dialog = LicenseDialog(self)
            if dialog.exec() != QDialog.DialogCode.Accepted or dialog.manager is None:
                self.license_manager.close()
                raise SystemExit(0)
            self.license_manager.close()
            self.license_manager = dialog.manager
            allowed, reason, self.license_state = self.license_manager.authorization()
            if not allowed:
                QMessageBox.critical(self, "Licencia no válida", reason)
                self.license_manager.close()
                raise SystemExit(1)

        self.database = Database()
        self.service = WorkshopService(self.database)

        central = QWidget()
        outer = QHBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(245)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(18, 24, 18, 20)
        brand = QLabel("eShokFix")
        brand.setObjectName("brand")
        tagline = QLabel("GESTIÓN DE TALLER")
        tagline.setObjectName("sideCaption")
        side.addWidget(brand)
        side.addWidget(tagline)
        side.addSpacing(24)

        self.stack = QStackedWidget()
        self.pages: dict[str, QWidget] = {}
        self.nav_buttons: dict[str, QPushButton] = {}
        for caption, key in self.NAV:
            button = QPushButton(caption)
            button.setObjectName("navButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(
                lambda _checked=False, page=key: self.open_page(page)
            )
            side.addWidget(button)
            self.nav_buttons[key] = button
        side.addStretch(1)
        side.addWidget(QLabel("eShokTech · Desktop"))
        outer.addWidget(sidebar)
        outer.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.setStyleSheet("""
            QMainWindow, QWidget { background:#F7F5FA; color:#292432; font-family:'Segoe UI'; }
            QFrame#sidebar { background:#FFFFFF; border-right:1px solid #E8E1F0; }
            QLabel#brand { color:#6C4AB6; font-size:28px; font-weight:800; }
            QLabel#sideCaption { color:#92889D; font-size:9px; font-weight:700; letter-spacing:2px; }
            QPushButton#navButton { text-align:left; border:0; border-radius:9px; padding:12px 10px; color:#655B70; font-size:13px; }
            QPushButton#navButton:hover { background:#F0EAF8; color:#6C4AB6; }
            QLabel#pageTitle { color:#30283A; font-size:25px; font-weight:800; }
            QLabel#sectionTitle { color:#30283A; font-size:17px; font-weight:700; padding-top:14px; }
            QLabel#muted { color:#91879B; font-size:12px; }
            QFrame#metric { background:white; border:1px solid #E8E1F0; border-radius:14px; min-height:94px; }
            QLabel#metricValue { color:#6C4AB6; font-size:25px; font-weight:800; }
            QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox { background:white; border:1px solid #DED6E8; border-radius:7px; padding:8px; }
            QTableWidget { background:white; border:1px solid #E8E1F0; border-radius:10px; gridline-color:#F0ECF4; }
            QHeaderView::section { background:#F0EAF8; color:#51445F; border:0; padding:9px; font-weight:700; }
            QPushButton#primary { background:#6C4AB6; color:white; border:0; border-radius:8px; padding:9px 16px; font-weight:700; }
            QPushButton#primary:hover { background:#57389A; }
        """)
        self.open_page("dashboard")

    def open_page(self, key: str) -> None:
        if key not in self.pages:
            if key == "dashboard":
                page = DashboardPage(self.service)
            elif key == "sync":
                page = SyncPage(self.database, self.license_manager)
            else:
                config = {
                    "orders": (
                        "Órdenes de servicio", "service_orders",
                        [("folio", "Folio"), ("status", "Estado"),
                         ("failure_description", "Falla"), ("technician", "Técnico"),
                         ("total", "Total"), ("paid", "Pagado")],
                    ),
                    "clients": (
                        "Clientes", "clients",
                        [("name", "Nombre"), ("phone", "Teléfono"),
                         ("whatsapp", "WhatsApp"), ("email", "Correo")],
                    ),
                    "suppliers": (
                        "Proveedores", "suppliers",
                        [("name", "Proveedor"), ("phone", "Teléfono"), ("whatsapp", "WhatsApp"), ("email", "Correo")],
                    ),
                    "purchases": (
                        "Compras", "purchases",
                        [("folio", "Folio"), ("status", "Estado"), ("total", "Total"), ("amount_paid", "Pagado"), ("payment_method", "Pago"), ("created_at", "Fecha")],
                    ),
                    "inventory": (
                        "Inventario y refacciones", "inventory_items",
                        [("sku", "SKU"), ("name", "Producto"), ("category", "Categoría"),
                         ("stock", "Existencia"), ("price", "Precio"),
                         ("wholesale_price", "Mayoreo")],
                    ),
                    "sales": (
                        "Punto de venta", "sales",
                        [("folio", "Folio"), ("subtotal", "Subtotal"),
                         ("discount", "Descuento"), ("total", "Total"),
                         ("payment_method", "Pago"), ("created_at", "Fecha")],
                    ),
                    "cash": (
                        "Caja y cortes", "cash_movements",
                        [("movement_type", "Tipo"), ("concept", "Concepto"),
                         ("amount", "Importe"), ("reference", "Referencia"),
                         ("created_at", "Fecha")],
                    ),
                    "warranties": (
                        "Garantías", "warranties",
                        [("order_id", "Orden"), ("status", "Estado"),
                         ("starts_at", "Inicio"), ("ends_at", "Vence"), ("days", "Días")],
                    ),
                    "reports": (
                        "Reportes", "sales",
                        [("folio", "Folio"), ("total", "Total"),
                         ("payment_method", "Método"), ("created_at", "Fecha")],
                    ),
                    "users": (
                        "Usuarios y permisos", "users",
                        [("username", "Usuario"), ("display_name", "Nombre"),
                         ("role", "Rol"), ("active", "Activo")],
                    ),
                    "settings": (
                        "Configuración", "settings",
                        [("key", "Parámetro"), ("value", "Valor")],
                    ),
                }
                title, table, columns = config[key]
                page = DataPage(self.service, table, title, columns)
            self.pages[key] = page
            self.stack.addWidget(page)

        page = self.pages[key]
        if isinstance(page, DashboardPage):
            page.refresh()
        if isinstance(page, DataPage):
            page.refresh()
        self.stack.setCurrentWidget(page)
        for name, button in self.nav_buttons.items():
            button.setStyleSheet(
                "background:#F0EAF8;color:#6C4AB6;font-weight:700;"
                if name == key else ""
            )


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("eShokFix")
    app.setOrganizationName("eShokTech")
    app.setFont(QFont("Segoe UI", 10))
    window = EShokFixWindow()
    window.show()
    return app.exec()
