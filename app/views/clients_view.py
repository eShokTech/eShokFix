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
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from app.models.client import Client
from app.services.client_service import (
    create_client,
    delete_client,
    get_client,
    search_clients,
    update_client,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_input import GlassInput
from app.ui.components.glass_message_box import GlassMessageBox


class ClientDialog(GlassDialog):
    """Formulario Glass para crear o editar un cliente."""

    def __init__(self, client=None, parent=None):
        super().__init__(
            parent=parent,
            title="Editar cliente" if client else "Nuevo cliente",
        )

        self.client = client

        self.setWindowTitle(
            "Editar cliente" if client else "Nuevo cliente"
        )
        self.setMinimumSize(500, 430)
        self.resize(560, 500)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(16)

        title = QLabel(
            "Editar cliente" if client else "Nuevo cliente"
        )
        title.setObjectName("dialogTitle")
        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )

        self.name_input = GlassInput()
        self.name_input.setPlaceholderText("Nombre completo")

        self.phone_input = GlassInput()
        self.phone_input.setPlaceholderText("Teléfono")

        self.whatsapp_input = GlassInput()
        self.whatsapp_input.setPlaceholderText("WhatsApp")

        self.email_input = GlassInput()
        self.email_input.setPlaceholderText("Correo electrónico")

        self.notes_input = GlassInput()
        self.notes_input.setPlaceholderText("Notas")

        form.addRow("Nombre *", self.name_input)
        form.addRow("Teléfono", self.phone_input)
        form.addRow("WhatsApp", self.whatsapp_input)
        form.addRow("Correo", self.email_input)
        form.addRow("Notas", self.notes_input)

        layout.addLayout(form)
        layout.addStretch()

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.addStretch()

        cancel_button = GlassButton(
            "Cancelar",
            variant=GlassButton.SECONDARY,
        )
        cancel_button.setMinimumWidth(120)
        cancel_button.setMinimumHeight(44)
        cancel_button.clicked.connect(self.reject)

        save_button = GlassButton(
            "Guardar",
            variant=GlassButton.PRIMARY,
        )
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

        self.setStyleSheet(
            """
            #dialogTitle {
                color: #292631;
                font-size: 22px;
                font-weight: 800;
            }

            QLabel {
                color: #625C6B;
                font-size: 13px;
                font-weight: 600;
            }
            """
        )

    def save(self):
        name = self.name_input.text().strip()

        if not name:
            GlassMessageBox.warning(
                self,
                "Dato requerido",
                "El nombre del cliente es obligatorio.",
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
                    self,
                    "Error",
                    "No se pudo actualizar el cliente.",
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
                    self,
                    "Error",
                    "No se pudo crear el cliente.",
                )
                return

        self.accept()


class ClientsView(QWidget):
    """Vista principal del módulo de clientes."""

    back_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.selected_client_id = None

        self.build_ui()
        self.load_clients()

    def build_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(35, 30, 35, 30)
        main_layout.setSpacing(18)

        # ============================================================
        # ENCABEZADO
        # ============================================================

        header = QHBoxLayout()
        header.setSpacing(12)

        self.back_button = GlassButton(
            "←  Servicios",
            variant=GlassButton.GHOST,
        )
        self.back_button.setMinimumWidth(135)
        self.back_button.setMinimumHeight(44)
        self.back_button.setObjectName("ghostButton")
        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        header.addWidget(self.back_button)

        title = QLabel("Clientes")
        title.setObjectName("pageTitle")

        header.addWidget(title)
        header.addStretch()

        self.new_button = GlassButton(
            "+ Nuevo cliente",
            variant=GlassButton.PRIMARY,
        )
        self.new_button.setMinimumWidth(165)
        self.new_button.setMinimumHeight(44)
        self.new_button.setObjectName("primaryButton")
        self.new_button.clicked.connect(self.new_client)

        header.addWidget(self.new_button)

        main_layout.addLayout(header)

        # ============================================================
        # BUSCADOR
        # ============================================================

        search_row = QHBoxLayout()
        search_row.setSpacing(10)

        self.search_input = GlassInput()
        self.search_input.setPlaceholderText(
            "⌕   Buscar por nombre, teléfono, WhatsApp o email..."
        )
        self.search_input.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )
        self.search_input.textChanged.connect(
            self.search_clients
        )

        search_row.addWidget(self.search_input)

        self.refresh_button = GlassButton(
            "Actualizar",
            variant=GlassButton.SECONDARY,
        )
        self.refresh_button.setMinimumWidth(125)
        self.refresh_button.setMinimumHeight(44)
        self.refresh_button.setObjectName("secondaryButton")
        self.refresh_button.clicked.connect(
            self.load_clients
        )

        search_row.addWidget(self.refresh_button)

        main_layout.addLayout(search_row)

        # ============================================================
        # TABLA
        # ============================================================

        table_frame = QFrame()
        table_frame.setObjectName("clientsTableFrame")

        table_layout = QVBoxLayout(table_frame)
        table_layout.setContentsMargins(8, 8, 8, 8)

        self.table = QTableWidget()
        self.table.setObjectName("clientsTable")
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(
            [
                "ID",
                "Cliente",
                "Teléfono",
                "WhatsApp",
                "Email",
            ]
        )

        self.table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )
        self.table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )
        self.table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )
        self.table.setAlternatingRowColors(False)
        self.table.setSortingEnabled(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)

        header_view = self.table.horizontalHeader()
        header_view.setStretchLastSection(True)
        header_view.setDefaultSectionSize(120)
        header_view.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        header_view.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Stretch,
        )
        header_view.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        header_view.setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.ResizeToContents,
        )
        header_view.setSectionResizeMode(
            4,
            QHeaderView.ResizeMode.Stretch,
        )

        self.table.itemSelectionChanged.connect(
            self.client_selected
        )

        table_layout.addWidget(self.table)
        main_layout.addWidget(table_frame, 1)

        # ============================================================
        # PANEL INFERIOR
        # ============================================================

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

        self.details_label = QLabel(
            "Selecciona un cliente de la lista."
        )
        self.details_label.setObjectName("detailsText")
        self.details_label.setWordWrap(True)

        details_layout.addWidget(self.details_label)
        details_layout.addStretch()

        actions = QHBoxLayout()
        actions.setSpacing(8)

        self.edit_button = GlassButton(
            "Editar",
            variant=GlassButton.SECONDARY,
        )
        self.edit_button.setEnabled(False)
        self.edit_button.clicked.connect(
            self.edit_client
        )

        self.delete_button = GlassButton(
            "Eliminar",
            variant=GlassButton.SECONDARY,
        )
        self.delete_button.setEnabled(False)
        self.delete_button.clicked.connect(
            self.remove_client
        )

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

        devices_text = QLabel(
            "Aquí aparecerán los equipos asociados "
            "a este cliente."
        )
        devices_text.setObjectName("detailsText")
        devices_text.setWordWrap(True)

        devices_layout.addWidget(devices_text)
        devices_layout.addStretch()

        self.add_device_button = GlassButton(
            "+ Agregar equipo",
            variant=GlassButton.SECONDARY,
        )
        self.add_device_button.setEnabled(False)

        devices_layout.addWidget(
            self.add_device_button,
            0,
            Qt.AlignmentFlag.AlignLeft,
        )

        bottom_layout.addWidget(devices, 1)
        main_layout.addLayout(bottom_layout)

        # ============================================================
        # ESTILO GLASS
        # ============================================================

        self.setStyleSheet(
            """
            #pageTitle {
                color: #292631;
                font-size: 26px;
                font-weight: 800;
            }

            #clientsTableFrame,
            #detailsCard {
                background: rgba(255, 255, 255, 185);
                border: 1px solid rgba(255, 255, 255, 205);
                border-radius: 18px;
            }

            #clientsTable {
                background: transparent;
                border: none;
                color: #4F4A58;
                selection-background-color: rgba(139, 88, 199, 45);
                selection-color: #292631;
                font-size: 13px;
                outline: none;
            }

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

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0px;
            }

            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {
                background: transparent;
            }
            """
        )

    def load_clients(self):
        self.search_input.blockSignals(True)
        self.search_input.clear()
        self.search_input.blockSignals(False)

        clients = search_clients("")

        self.populate_table(clients)

    def search_clients(self, text):
        clients = search_clients(text.strip())
        self.populate_table(clients)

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
        self.details_label.setText(
            "Selecciona un cliente de la lista."
        )

        self.edit_button.setEnabled(False)
        self.delete_button.setEnabled(False)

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
            f"Teléfono: {client.phone or 'No registrado'}<br>"
            f"WhatsApp: {client.whatsapp or 'No registrado'}<br>"
            f"Email: {client.email or 'No registrado'}<br><br>"
            f"Notas: {client.notes or 'Sin notas'}"
        )

        self.edit_button.setEnabled(True)
        self.delete_button.setEnabled(True)

    def new_client(self):
        dialog = ClientDialog(parent=self)

        if dialog.exec() == QDialog.Accepted:
            self.load_clients()

    def edit_client(self):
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
        if self.selected_client_id is None:
            return

        client = get_client(self.selected_client_id)

        if client is None:
            self.load_clients()
            return

        confirmation = GlassMessageBox.question(
            self,
            "Eliminar cliente",
            (
                f"¿Seguro que deseas eliminar a "
                f"'{client.name}'?\n\n"
                "Esta acción no se puede deshacer."
            ),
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