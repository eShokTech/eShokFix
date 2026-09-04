from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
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


class ClientDialog(QDialog):
    """Formulario para crear o editar un cliente."""

    def __init__(self, client=None, parent=None):
        super().__init__(parent)

        self.client = client

        if client:
            self.setWindowTitle("Editar cliente")
        else:
            self.setWindowTitle("Nuevo cliente")

        self.setMinimumWidth(450)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(25, 25, 25, 25)
        layout.setSpacing(18)

        title = QLabel(
            "Editar cliente" if client else "Nuevo cliente"
        )
        title.setObjectName("dialogTitle")

        layout.addWidget(title)

        form = QFormLayout()
        form.setSpacing(12)

        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Nombre completo")

        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("Teléfono")

        self.whatsapp_input = QLineEdit()
        self.whatsapp_input.setPlaceholderText("WhatsApp")

        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Correo electrónico")

        self.notes_input = QLineEdit()
        self.notes_input.setPlaceholderText("Notas")

        form.addRow("Nombre *", self.name_input)
        form.addRow("Teléfono", self.phone_input)
        form.addRow("WhatsApp", self.whatsapp_input)
        form.addRow("Email", self.email_input)
        form.addRow("Notas", self.notes_input)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel
        )

        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        if client:
            self.name_input.setText(client.name)
            self.phone_input.setText(client.phone)
            self.whatsapp_input.setText(client.whatsapp)
            self.email_input.setText(client.email)
            self.notes_input.setText(client.notes)

        self.setStyleSheet(
            """
            QDialog {
                background-color: #F7F7FA;
            }

            #dialogTitle {
                color: #292631;
                font-size: 20px;
                font-weight: 700;
            }

            QLabel {
                color: #5F5A68;
                font-size: 13px;
            }

            QLineEdit {
                background-color: #FFFFFF;
                border: 1px solid #E4E1EA;
                border-radius: 8px;
                padding: 9px 11px;
                color: #292631;
            }

            QLineEdit:focus {
                border: 1px solid #6C4AB6;
            }

            QPushButton {
                background-color: #FFFFFF;
                border: 1px solid #DED9E7;
                border-radius: 8px;
                padding: 8px 18px;
                color: #5F5A68;
            }

            QPushButton:hover {
                background-color: #F3EFFB;
            }

            QDialogButtonBox QPushButton[text="Save"] {
                background-color: #6C4AB6;
                color: #FFFFFF;
                border: none;
            }
            """
        )

    def save(self):
        name = self.name_input.text().strip()

        if not name:
            QMessageBox.warning(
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
                QMessageBox.critical(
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
                QMessageBox.critical(
                    self,
                    "Error",
                    "No se pudo crear el cliente.",
                )
                return

        self.accept()


class ClientsView(QWidget):
    """Vista principal del módulo de clientes."""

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

        title = QLabel("Clientes")
        title.setObjectName("pageTitle")

        header.addWidget(title)
        header.addStretch()

        self.new_button = QPushButton("+ Nuevo cliente")
        self.new_button.setObjectName("primaryButton")
        self.new_button.setCursor(Qt.PointingHandCursor)
        self.new_button.clicked.connect(self.new_client)

        header.addWidget(self.new_button)

        main_layout.addLayout(header)

        # ============================================================
        # BUSCADOR
        # ============================================================

        search_frame = QFrame()
        search_frame.setObjectName("searchFrame")

        search_layout = QHBoxLayout(search_frame)
        search_layout.setContentsMargins(15, 10, 15, 10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Buscar por nombre, teléfono, WhatsApp o email..."
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.search_clients)

        search_layout.addWidget(self.search_input)

        self.refresh_button = QPushButton("Actualizar")
        self.refresh_button.setCursor(Qt.PointingHandCursor)
        self.refresh_button.clicked.connect(self.load_clients)

        search_layout.addWidget(self.refresh_button)

        main_layout.addWidget(search_frame)

        # ============================================================
        # TABLA
        # ============================================================

        self.table = QTableWidget()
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

        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setDefaultSectionSize(120)

        self.table.itemSelectionChanged.connect(
            self.client_selected
        )

        main_layout.addWidget(self.table, 1)

        # ============================================================
        # PANEL INFERIOR
        # ============================================================

        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(18)

        # ------------------------------------------------------------
        # DATOS DEL CLIENTE
        # ------------------------------------------------------------

        details = QFrame()
        details.setObjectName("detailsCard")

        details_layout = QVBoxLayout(details)
        details_layout.setContentsMargins(20, 18, 20, 18)
        details_layout.setSpacing(8)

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

        self.edit_button = QPushButton("Editar")
        self.edit_button.setEnabled(False)
        self.edit_button.setCursor(Qt.PointingHandCursor)
        self.edit_button.clicked.connect(self.edit_client)

        self.delete_button = QPushButton("Eliminar")
        self.delete_button.setEnabled(False)
        self.delete_button.setCursor(Qt.PointingHandCursor)
        self.delete_button.clicked.connect(self.remove_client)

        actions.addWidget(self.edit_button)
        actions.addWidget(self.delete_button)
        actions.addStretch()

        details_layout.addLayout(actions)

        bottom_layout.addWidget(details, 1)

        # ------------------------------------------------------------
        # EQUIPOS
        # ------------------------------------------------------------

        devices = QFrame()
        devices.setObjectName("detailsCard")

        devices_layout = QVBoxLayout(devices)
        devices_layout.setContentsMargins(20, 18, 20, 18)
        devices_layout.setSpacing(8)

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

        add_device_button = QPushButton("+ Agregar equipo")
        add_device_button.setEnabled(False)
        add_device_button.setCursor(Qt.PointingHandCursor)

        devices_layout.addWidget(add_device_button)

        bottom_layout.addWidget(devices, 1)

        main_layout.addLayout(bottom_layout)

        # ============================================================
        # ESTILO
        # ============================================================

        self.setStyleSheet(
            """
            #pageTitle {
                color: #292631;
                font-size: 26px;
                font-weight: 700;
            }

            #primaryButton {
                background-color: #6C4AB6;
                color: #FFFFFF;
                border: none;
                border-radius: 9px;
                padding: 10px 18px;
                font-size: 13px;
                font-weight: 600;
            }

            #primaryButton:hover {
                background-color: #5E3FA4;
            }

            #searchFrame {
                background-color: #FFFFFF;
                border: 1px solid #E7E4ED;
                border-radius: 11px;
            }

            QLineEdit {
                background-color: #FFFFFF;
                border: 1px solid #E4E1EA;
                border-radius: 8px;
                padding: 9px 12px;
                color: #292631;
            }

            QLineEdit:focus {
                border: 1px solid #6C4AB6;
            }

            QTableWidget {
                background-color: #FFFFFF;
                border: 1px solid #ECEAF0;
                border-radius: 12px;
                gridline-color: #F0EEF3;
                color: #4F4A58;
                selection-background-color: #F0EAF9;
                selection-color: #292631;
                font-size: 13px;
            }

            QTableWidget::item {
                padding: 8px;
            }

            QHeaderView::section {
                background-color: #FAF9FC;
                color: #6A6572;
                border: none;
                border-bottom: 1px solid #ECEAF0;
                padding: 10px;
                font-size: 12px;
                font-weight: 600;
            }

            #detailsCard {
                background-color: #FFFFFF;
                border: 1px solid #ECEAF0;
                border-radius: 12px;
            }

            #sectionTitle {
                color: #292631;
                font-size: 16px;
                font-weight: 600;
            }

            #detailsText {
                color: #77717F;
                font-size: 13px;
            }

            QPushButton {
                background-color: #FFFFFF;
                border: 1px solid #DED9E7;
                border-radius: 8px;
                padding: 8px 14px;
                color: #5F5A68;
                font-size: 13px;
            }

            QPushButton:hover {
                background-color: #F3EFFB;
                color: #6C4AB6;
            }

            QPushButton:disabled {
                color: #B7B2BE;
                background-color: #F7F6F9;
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
            QMessageBox.warning(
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

        confirmation = QMessageBox.question(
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

            QMessageBox.information(
                self,
                "Cliente eliminado",
                "El cliente fue eliminado correctamente.",
            )

        else:
            QMessageBox.critical(
                self,
                "Error",
                "No se pudo eliminar el cliente.",
            )