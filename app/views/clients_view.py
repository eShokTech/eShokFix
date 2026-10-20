from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.models.client import Client
from app.models.device import Device
from app.services.permission_service import has_permission
from app.services.client_service import (
    create_client,
    delete_client,
    get_client,
    search_clients,
    update_client,
)
from app.services.device_service import create_device, get_devices_by_client
from app.services.service_order_service import get_latest_service_order_by_device
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_input import GlassInput
from app.ui.components.glass_message_box import GlassMessageBox
from app.views.client_fidelity_dialog import ClientFidelityDialog


class ClientDialog(GlassDialog):
    """Formulario Glass para crear o editar un cliente."""

    def __init__(self, client=None, parent=None):
        super().__init__(
            parent=parent,
            title="Editar cliente" if client else "Nuevo cliente",
        )
        self.client = client
        self.setWindowTitle("Editar cliente" if client else "Nuevo cliente")
        self.setMinimumSize(500, 430)
        self.resize(560, 500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(16)

        title = QLabel("Editar cliente" if client else "Nuevo cliente")
        title.setObjectName("dialogTitle")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        self.name_input = GlassInput()
        self.name_input.setPlaceholderText("Nombre completo")
        self.phone_input = GlassInput()
        self.phone_input.setPlaceholderText("Número para llamadas")
        self.whatsapp_input = GlassInput()
        self.whatsapp_input.setPlaceholderText("Número exclusivo para WhatsApp")
        self.email_input = GlassInput()
        self.email_input.setPlaceholderText("Correo electrónico")
        self.notes_input = GlassInput()
        self.notes_input.setPlaceholderText("Notas")

        form.addRow("Nombre *", self.name_input)
        form.addRow("Teléfono (llamadas)", self.phone_input)
        form.addRow("WhatsApp (mensajes)", self.whatsapp_input)
        form.addRow("Correo", self.email_input)
        form.addRow("Notas", self.notes_input)
        layout.addLayout(form)
        layout.addStretch()

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch()

        cancel_button = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        cancel_button.setMinimumWidth(120)
        cancel_button.setMinimumHeight(44)
        cancel_button.clicked.connect(self.reject)

        save_button = GlassButton("Guardar", variant=GlassButton.PRIMARY)
        save_button.setMinimumWidth(120)
        save_button.setMinimumHeight(44)
        save_button.clicked.connect(self.save)

        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)
        layout.addLayout(buttons)

        if client:
            self.name_input.setText(client.name)
            self.phone_input.setText(client.phone)
            self.whatsapp_input.setText(client.whatsapp)
            self.email_input.setText(client.email)
            self.notes_input.setText(client.notes)

        self.setStyleSheet("""
            #dialogTitle { color: #292631; font-size: 22px; font-weight: 800; }
            QLabel { color: #625C6B; font-size: 13px; font-weight: 600; }
        """)

    def save(self):
        name = self.name_input.text().strip()
        if not name:
            GlassMessageBox.warning(
                self, "Dato requerido", "El nombre del cliente es obligatorio."
            )
            self.name_input.setFocus()
            return

        if self.client:
            self.client.name = name
            self.client.phone = self.phone_input.text().strip()
            self.client.whatsapp = self.whatsapp_input.text().strip()
            self.client.email = self.email_input.text().strip()
            self.client.notes = self.notes_input.text().strip()

            if not update_client(self.client):
                GlassMessageBox.critical(
                    self, "Error", "No se pudo actualizar el cliente."
                )
                return
        else:
            client = Client(
                name=name,
                phone=self.phone_input.text().strip(),
                whatsapp=self.whatsapp_input.text().strip(),
                email=self.email_input.text().strip(),
                notes=self.notes_input.text().strip(),
            )
            client_id = create_client(client)
            if not client_id:
                GlassMessageBox.critical(
                    self, "Error", "No se pudo crear el cliente."
                )
                return

        self.accept()


class DeviceDialog(GlassDialog):
    """Formulario Glass para registrar un equipo dentro de un cliente."""

    def __init__(self, client, parent=None):
        super().__init__(parent=parent, title="Agregar equipo")
        self.client = client
        self.setWindowTitle("Agregar equipo")
        self.setMinimumSize(520, 520)
        self.resize(580, 570)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(14)

        title = QLabel(f"Equipo de {client.name}")
        title.setObjectName("dialogTitle")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(11)

        self.brand_input = GlassInput()
        self.brand_input.setPlaceholderText("Marca")
        self.model_input = GlassInput()
        self.model_input.setPlaceholderText("Modelo")
        self.imei_input = GlassInput()
        self.imei_input.setPlaceholderText("IMEI")
        self.imei2_input = GlassInput()
        self.imei2_input.setPlaceholderText("IMEI 2")
        self.serial_input = GlassInput()
        self.serial_input.setPlaceholderText("Número de serie")
        self.color_input = GlassInput()
        self.color_input.setPlaceholderText("Color")
        self.password_input = GlassInput()
        self.password_input.setPlaceholderText("Referencia de seguridad / acceso")
        self.notes_input = GlassInput()
        self.notes_input.setPlaceholderText("Notas del equipo")

        form.addRow("Marca *", self.brand_input)
        form.addRow("Modelo *", self.model_input)
        form.addRow("IMEI", self.imei_input)
        form.addRow("IMEI 2", self.imei2_input)
        form.addRow("Serie", self.serial_input)
        form.addRow("Color", self.color_input)
        form.addRow("Seguridad", self.password_input)
        form.addRow("Notas", self.notes_input)
        layout.addLayout(form)
        layout.addStretch()

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.setSpacing(10)
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        save = GlassButton("Guardar equipo", variant=GlassButton.PRIMARY)
        cancel.setMinimumWidth(125)
        save.setMinimumWidth(145)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self.save)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addLayout(buttons)

        self.setStyleSheet("""
            #dialogTitle { color: #292631; font-size: 22px; font-weight: 800; }
            QLabel { color: #625C6B; font-size: 13px; font-weight: 600; }
        """)

    def save(self):
        brand = self.brand_input.text().strip()
        model = self.model_input.text().strip()
        if not brand or not model:
            GlassMessageBox.warning(
                self, "Dato requerido", "Marca y modelo son obligatorios."
            )
            return

        device = Device(
            client_id=self.client.id,
            brand=brand,
            model=model,
            imei=self.imei_input.text().strip(),
            imei2=self.imei2_input.text().strip(),
            serial_number=self.serial_input.text().strip(),
            color=self.color_input.text().strip(),
            password_note=self.password_input.text().strip(),
            notes=self.notes_input.text().strip(),
        )

        try:
            device_id = create_device(device)
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "Equipo",
                f"No se pudo registrar el equipo.\\n\\n{exc}",
            )
            return

        if not device_id:
            GlassMessageBox.critical(
                self, "Equipo", "No se pudo registrar el equipo."
            )
            return

        self.accept()


class ClientsView(QWidget):
    """Vista principal del módulo de clientes."""

    back_requested = Signal()
    expediente_requested = Signal(int)

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or getattr(parent, "user", None) or {}
        self.selected_client_id = None
        self.selected_device_id = None
        self.build_ui()
        self.load_clients()

    def build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(35, 30, 35, 30)
        main_layout.setSpacing(18)

        header = QHBoxLayout()
        header.setSpacing(12)

        self.back_button = GlassButton("←  Servicios", variant=GlassButton.GHOST)
        self.back_button.setMinimumWidth(135)
        self.back_button.setMinimumHeight(44)
        self.back_button.setObjectName("ghostButton")
        self.back_button.clicked.connect(self.back_requested.emit)
        header.addWidget(self.back_button)

        title = QLabel("Clientes")
        title.setObjectName("pageTitle")
        header.addWidget(title)
        header.addStretch()

        self.new_button = GlassButton(
            "+ Nuevo cliente", variant=GlassButton.PRIMARY
        )
        self.new_button.setMinimumWidth(165)
        self.new_button.setMinimumHeight(44)
        self.new_button.setObjectName("primaryButton")
        self.new_button.clicked.connect(self.new_client)
        self.new_button.setEnabled(has_permission(self.user, "clients.create"))
        header.addWidget(self.new_button)
        main_layout.addLayout(header)

        search_row = QHBoxLayout()
        search_row.setSpacing(10)

        self.search_input = GlassInput()
        self.search_input.setPlaceholderText(
            "⌕   Buscar por nombre, teléfono, WhatsApp o email..."
        )
        self.search_input.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        self.search_input.textChanged.connect(self.search_clients)
        search_row.addWidget(self.search_input)

        self.refresh_button = GlassButton(
            "Actualizar", variant=GlassButton.SECONDARY
        )
        self.refresh_button.setMinimumWidth(125)
        self.refresh_button.setMinimumHeight(44)
        self.refresh_button.setObjectName("secondaryButton")
        self.refresh_button.clicked.connect(self.load_clients)
        search_row.addWidget(self.refresh_button)
        main_layout.addLayout(search_row)

        table_frame = QFrame()
        table_frame.setObjectName("clientsTableFrame")
        table_layout = QVBoxLayout(table_frame)
        table_layout.setContentsMargins(8, 8, 8, 8)

        self.table = QTableWidget()
        self.table.setObjectName("clientsTable")
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Cliente", "Teléfono", "WhatsApp", "Email"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(False)
        self.table.setSortingEnabled(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)

        header_view = self.table.horizontalHeader()
        header_view.setStretchLastSection(True)
        header_view.setDefaultSectionSize(120)
        header_view.setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        header_view.setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        header_view.setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents
        )
        header_view.setSectionResizeMode(
            3, QHeaderView.ResizeMode.ResizeToContents
        )
        header_view.setSectionResizeMode(
            4, QHeaderView.ResizeMode.Stretch
        )
        self.table.itemSelectionChanged.connect(self.client_selected)

        table_layout.addWidget(self.table)
        main_layout.addWidget(table_frame, 1)

        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(14)

        details = QFrame()
        details.setObjectName("detailsCard")
        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(20, 18, 20, 18)
        details_layout.setSpacing(10)

        details_title = QLabel("Datos del cliente")
        details_title.setObjectName("sectionTitle")
        details_layout.addWidget(details_title)

        self.details_label = QLabel("Selecciona un cliente de la lista.")
        self.details_label.setObjectName("detailsText")
        self.details_label.setWordWrap(True)
        details_layout.addWidget(self.details_label)
        details_layout.addStretch()

        actions = QHBoxLayout()
        actions.setSpacing(8)

        self.fidelity_button = GlassButton(
            "Fidelidad", variant=GlassButton.PRIMARY
        )
        self.fidelity_button.setEnabled(False)
        self.fidelity_button.clicked.connect(self.show_fidelity)

        self.edit_button = GlassButton(
            "Editar", variant=GlassButton.SECONDARY
        )
        self.edit_button.setEnabled(False)
        self.edit_button.clicked.connect(self.edit_client)

        self.delete_button = GlassButton(
            "Eliminar", variant=GlassButton.SECONDARY
        )
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(self.remove_client)

        actions.addWidget(self.fidelity_button)
        actions.addWidget(self.edit_button)
        actions.addWidget(self.delete_button)
        actions.addStretch()
        details_layout.addLayout(actions)
        bottom_layout.addWidget(details, 1)

        devices = QFrame()
        devices.setObjectName("detailsCard")
        devices_layout = QVBoxLayout(devices)
        devices_layout.setContentsMargins(20, 18, 20, 18)
        devices_layout.setSpacing(10)

        devices_title = QLabel("Equipos")
        devices_title.setObjectName("sectionTitle")
        devices_layout.addWidget(devices_title)

        self.devices_list = QListWidget()
        self.devices_list.setObjectName("devicesList")
        self.devices_list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.devices_list.setMinimumHeight(120)
        self.devices_list.itemSelectionChanged.connect(self.device_selected)
        devices_layout.addWidget(self.devices_list, 1)

        device_actions = QHBoxLayout()
        device_actions.setSpacing(8)

        self.view_expediente_button = GlassButton(
            "Ver expediente", variant=GlassButton.PRIMARY
        )
        self.view_expediente_button.setEnabled(False)
        self.view_expediente_button.clicked.connect(
            self.view_selected_expediente
        )

        self.add_device_button = GlassButton(
            "+ Agregar equipo", variant=GlassButton.SECONDARY
        )
        self.add_device_button.setEnabled(False)
        self.add_device_button.clicked.connect(self.add_device)

        device_actions.addWidget(self.view_expediente_button)
        device_actions.addWidget(self.add_device_button)
        devices_layout.addLayout(device_actions)

        bottom_layout.addWidget(devices, 1)
        main_layout.addLayout(bottom_layout)

        self.setStyleSheet("""
            #pageTitle {
                color: #292631;
                font-size: 26px;
                font-weight: 800;
            }

            #clientsTableFrame, #detailsCard {
                background: rgba(255, 255, 255, 185);
                border: 1px solid rgba(255, 255, 255, 205);
                border-radius: 18px;
            }

            #clientsTable {
                background: transparent;
                border: none;
                color: #4F4A58;
                selection-background-color: #E5D5F6;
                selection-color: #292631;
                font-size: 13px;
                outline: none;
            }

            #clientsTable::item:selected { background-color:#E5D5F6; color:#30263A; border:1px solid #C6A8E8; }
            #clientsTable::item:focus { outline:none; border:none; }

            #clientsTable::item {
                padding: 10px 8px;
                border-bottom: 1px solid rgba(220, 214, 230, 90);
            }

            #clientsTable::item:selected {
                background: rgba(139, 88, 199, 38);
                color: #292631;
            }

            QHeaderView::section {
                background: rgba(250, 248, 253, 210);
                color: #6A6572;
                border: none;
                border-bottom: 1px solid rgba(220, 214, 230, 120);
                padding: 10px 8px;
                font-size: 12px;
                font-weight: 700;
            }

            #sectionTitle {
                color: #292631;
                font-size: 16px;
                font-weight: 750;
            }

            #detailsText {
                color: #77717F;
                font-size: 13px;
            }

            #devicesList {
                background: rgba(250, 248, 253, 180);
                border: 1px solid rgba(220, 214, 230, 150);
                border-radius: 12px;
                color: #4F4A58;
                padding: 5px;
                outline: none;
            }

            #devicesList::item {
                padding: 9px 10px;
                border-radius: 8px;
            }

            #devicesList::item:selected {
                background: rgba(139, 88, 199, 38);
                color: #292631;
            }

            QScrollBar:vertical {
                background: transparent;
                width: 9px;
                margin: 4px 2px;
            }

            QScrollBar::handle:vertical {
                background: rgba(180, 168, 205, 150);
                border-radius: 5px;
                min-height: 30px;
            }

            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }

            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)

    def _ensure_action_permission(self, permission_key, action_label):
        if has_permission(self.user, permission_key):
            return True
        GlassMessageBox.warning(
            self, "Acción no permitida",
            f"Tu rol no tiene permiso para {action_label}. Solicita autorización al administrador.",
        )
        return False

    def load_clients(self):
        self.search_input.blockSignals(True)
        self.search_input.clear()
        self.search_input.blockSignals(False)
        self.populate_table(search_clients(""))

    def search_clients(self, text):
        self.populate_table(search_clients(text.strip()))

    def populate_table(self, clients):
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)

        for client in clients:
            row = self.table.rowCount()
            self.table.insertRow(row)
            values = [
                str(client.id),
                client.name,
                client.phone,
                client.whatsapp,
                client.email,
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value or "")
                item.setData(Qt.UserRole, client.id)
                self.table.setItem(row, column, item)

        self.table.setSortingEnabled(True)
        self.selected_client_id = None
        self.details_label.setText("Selecciona un cliente de la lista.")
        self.edit_button.setEnabled(False)
        self.delete_button.setEnabled(False)
        self.fidelity_button.setEnabled(False)
        self.devices_list.clear()
        self.selected_device_id = None
        self.view_expediente_button.setEnabled(False)
        self.add_device_button.setEnabled(False)

    def client_selected(self):
        row = self.table.currentRow()
        if row < 0:
            return

        item = self.table.item(row, 0)
        if item is None:
            return

        client_id = item.data(Qt.UserRole)
        if client_id is None:
            return

        self.selected_client_id = int(client_id)
        client = get_client(self.selected_client_id)

        if client is None:
            self.selected_client_id = None
            return

        self.details_label.setText(
            f"<b>{client.name}</b><br><br>"
            f"Teléfono (llamadas): {client.phone or 'No registrado'}<br>"
            f"WhatsApp (mensajes): {client.whatsapp or 'No registrado'}<br>"
            f"Email: {client.email or 'No registrado'}<br><br>"
            f"Notas: {client.notes or 'Sin notas'}"
        )

        self.edit_button.setEnabled(has_permission(self.user, "clients.edit"))
        self.delete_button.setEnabled(has_permission(self.user, "clients.delete"))
        self.fidelity_button.setEnabled(True)
        self.add_device_button.setEnabled(has_permission(self.user, "clients.add_device"))
        self.load_devices()

    def show_fidelity(self):
        if self.selected_client_id is None:
            return

        client = get_client(self.selected_client_id)
        if client is None:
            GlassMessageBox.warning(
                self, "Cliente no encontrado", "El cliente ya no existe."
            )
            return

        dialog = ClientFidelityDialog(client, parent=self)
        dialog.exec()

    def load_devices(self):
        self.devices_list.clear()
        self.selected_device_id = None
        self.view_expediente_button.setEnabled(False)

        if self.selected_client_id is None:
            return

        for device in get_devices_by_client(self.selected_client_id):
            label = " ".join(
                part for part in [device.brand, device.model] if part
            ) or "Equipo sin identificar"

            item = QListWidgetItem(
                f"Equipo {device.client_device_number or '-'} · {label}"
            )
            item.setData(Qt.UserRole, device.id)
            item.setToolTip(
                f"IMEI: {device.imei or 'No registrado'}\\n"
                f"Serie: {device.serial_number or 'No registrado'}"
            )
            self.devices_list.addItem(item)

        if self.devices_list.count() == 0:
            item = QListWidgetItem(
                "Este cliente aún no tiene equipos registrados."
            )
            item.setFlags(Qt.ItemIsEnabled)
            self.devices_list.addItem(item)

    def device_selected(self):
        items = self.devices_list.selectedItems()
        if not items:
            self.selected_device_id = None
            self.view_expediente_button.setEnabled(False)
            return

        device_id = items[0].data(Qt.UserRole)
        if device_id is None:
            self.selected_device_id = None
            self.view_expediente_button.setEnabled(False)
            return

        self.selected_device_id = int(device_id)
        self.view_expediente_button.setEnabled(
            get_latest_service_order_by_device(self.selected_device_id)
            is not None
        )

    def add_device(self):
        if not self._ensure_action_permission("clients.add_device", "registrar equipos adicionales"):
            return

        if self.selected_client_id is None:
            return

        client = get_client(self.selected_client_id)
        if client is None:
            return

        dialog = DeviceDialog(client, parent=self)
        if dialog.exec() == QDialog.Accepted:
            self.load_devices()
            GlassMessageBox.information(
                self,
                "Equipo agregado",
                "El equipo fue agregado correctamente al cliente.",
            )

    def view_selected_expediente(self):
        if self.selected_device_id is None:
            return

        order = get_latest_service_order_by_device(self.selected_device_id)
        if order is None:
            GlassMessageBox.information(
                self,
                "Expediente",
                "Este equipo todavía no tiene un expediente registrado.",
            )
            return

        self.expediente_requested.emit(order.id)

    def new_client(self):
        if not self._ensure_action_permission("clients.create", "registrar clientes"):
            return

        dialog = ClientDialog(parent=self)
        if dialog.exec() == QDialog.Accepted:
            self.load_clients()

    def edit_client(self):
        if not self._ensure_action_permission("clients.edit", "modificar datos de clientes"):
            return

        if self.selected_client_id is None:
            return

        client = get_client(self.selected_client_id)
        if client is None:
            GlassMessageBox.warning(
                self,
                "Cliente no encontrado",
                "El cliente ya no existe.",
            )
            self.load_clients()
            return

        dialog = ClientDialog(client=client, parent=self)
        if dialog.exec() == QDialog.Accepted:
            self.load_clients()

    def remove_client(self):
        if not self._ensure_action_permission("clients.delete", "eliminar clientes"):
            return

        if self.selected_client_id is None:
            return

        client = get_client(self.selected_client_id)
        if client is None:
            self.load_clients()
            return

        confirmation = GlassMessageBox.question(
            self,
            "Eliminar cliente",
            f"¿Seguro que deseas eliminar a '{client.name}'?\\n\\n"
            "Esta acción no se puede deshacer.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if confirmation != QMessageBox.Yes:
            return

        if delete_client(self.selected_client_id):
            self.load_clients()
            GlassMessageBox.information(
                self,
                "Cliente eliminado",
                "El cliente fue eliminado correctamente.",
            )
        else:
            GlassMessageBox.critical(
                self,
                "Error",
                "No se pudo eliminar el cliente.",
            )
