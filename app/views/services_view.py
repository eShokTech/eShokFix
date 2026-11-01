from urllib.parse import quote

from PySide6.QtCore import QUrl, Qt, Signal
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (
    QFrame,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QInputDialog,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.services.device_service import get_device
from app.services.client_service import get_client
from app.utils.identifiers import (
    format_client_code,
    format_device_code,
    format_order_code,
)
from app.services.permission_service import has_permission
from app.services.service_order_service import (
    get_service_orders,
    get_available_actions,
    apply_service_order_action,
    STATUS_REGISTRADO,
    STATUS_DIAGNOSTICO,
    STATUS_ESPERANDO_AUTORIZACION,
    STATUS_EN_REPARACION,
    STATUS_LISTO,
    STATUS_ENTREGADO,
    STATUS_CANCELADO,
)
from app.services.service_order_status_visual import get_status_visual
from app.services.search_service import search
from app.views.new_service_view import NewServiceView
from app.views.expediente_view import ExpedienteView
from app.views.evidence_view import EvidenceView
from app.views.timeline_view import TimelineView
from app.ui.components.glass_input import GlassInput
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_message_box import GlassMessageBox


class ServicesView(QWidget):
    clients_requested = Signal()
    warranty_requested = Signal()

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or getattr(parent, "user", None) or {}

        self.selected_order_id = None
        self._service_form = None
        self._expediente_view = None
        self._evidence_view = None
        self._timeline_view = None
        self._repair_pos_dialog = None

        self.build_ui()
        self.load_orders()

    def build_ui(self):
        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(35, 30, 35, 30)
        self.main_layout.setSpacing(0)

        self.pages = QStackedWidget()
        self.pages.setObjectName("servicesPages")
        self.main_layout.addWidget(self.pages)

        # =====================================================
        # SERVICIOS
        # =====================================================

        self.services_page = QWidget()

        self.services_layout = QVBoxLayout(
            self.services_page
        )

        self.services_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self.services_layout.setSpacing(
            18
        )

        # -----------------------------------------------------
        # HEADER
        # -----------------------------------------------------

        header = QHBoxLayout()
        header.setSpacing(12)

        self.title_label = QLabel(
            "Servicios"
        )

        self.title_label.setObjectName(
            "pageTitle"
        )

        header.addWidget(
            self.title_label
        )

        header.addStretch()

        self.clients_button = GlassButton(
            "Clientes",
            variant=GlassButton.SECONDARY,
        )

        self.clients_button.setObjectName(
            "secondaryButton"
        )

        self.clients_button.setMinimumWidth(
            140
        )

        self.clients_button.setMinimumHeight(
            42
        )

        self.clients_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.clients_button.clicked.connect(
            self.clients_requested.emit
        )

        header.addWidget(
            self.clients_button
        )

        self.warranty_button = GlassButton(
            "Garantías",
            variant=GlassButton.SECONDARY,
        )

        self.warranty_button.setObjectName(
            "secondaryButton"
        )

        self.warranty_button.setMinimumWidth(
            140
        )

        self.warranty_button.setMinimumHeight(
            42
        )

        self.warranty_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.warranty_button.clicked.connect(
            self.warranty_requested.emit
        )

        header.addWidget(
            self.warranty_button
        )

        self.new_button = GlassButton(
            "+ Nuevo expediente",
            variant=GlassButton.PRIMARY,
        )

        self.new_button.setObjectName(
            "primaryButton"
        )

        self.new_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.new_button.setMinimumHeight(
            42
        )

        self.new_button.clicked.connect(
            lambda checked=False: self.open_new_service()
        )
        self.new_button.setEnabled(has_permission(self.user, "services.create"))

        header.addWidget(
            self.new_button
        )

        self.services_layout.addLayout(
            header
        )

        # -----------------------------------------------------
        # SEARCH
        #
        # Aquí NO va Emme.
        # Esta búsqueda es exclusiva de Servicios.
        # -----------------------------------------------------

        self.search_input = GlassInput()

        self.search_input.setPlaceholderText(
            "⌕   Buscar folio, cliente, teléfono, IMEI, serie o servicio..."
        )

        self.search_input.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self.search_input.textChanged.connect(
            self.on_search_changed
        )

        self.services_layout.addWidget(
            self.search_input
        )

        # -----------------------------------------------------
        # FILTERS
        # -----------------------------------------------------

        filters_layout = QHBoxLayout()
        filters_layout.setSpacing(8)

        self.filter_buttons = []

        filters = [
            ("Todos", ""),
            ("Registrados", STATUS_REGISTRADO),
            ("Diagnóstico", STATUS_DIAGNOSTICO),
            (
                "Esperando autorización",
                STATUS_ESPERANDO_AUTORIZACION,
            ),
            (
                "En reparación",
                STATUS_EN_REPARACION,
            ),
            ("Listos", STATUS_LISTO),
            ("Entregados", STATUS_ENTREGADO),
            ("Cancelados", STATUS_CANCELADO),
        ]

        for text, status in filters:
            button = QPushButton(text)

            button.setObjectName(
                "filterButton"
            )

            button.setCursor(
                Qt.CursorShape.PointingHandCursor
            )

            button.setCheckable(
                True
            )

            if status == "":
                button.setChecked(
                    True
                )

            button.clicked.connect(
                lambda checked=False, value=status:
                    self.set_status_filter(value)
            )

            filters_layout.addWidget(
                button
            )

            self.filter_buttons.append(
                (
                    button,
                    status,
                )
            )

        filters_layout.addStretch()

        self.services_layout.addLayout(
            filters_layout
        )

        # -----------------------------------------------------
        # TABLE
        # -----------------------------------------------------

        table_frame = QFrame()

        table_frame.setObjectName(
            "tableFrame"
        )

        table_layout = QVBoxLayout(
            table_frame
        )

        table_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self.table = QTableWidget()

        self.table.setObjectName(
            "servicesTable"
        )

        self.table.setColumnCount(
            8
        )

        self.table.setHorizontalHeaderLabels(
            [
                "Folio",
                "Cliente",
                "Equipo",
                "Servicio solicitado",
                "Estado",
                "Cotización",
                "Anticipo",
                "Saldo",
            ]
        )

        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.table.setSelectionMode(
            QTableWidget.SelectionMode.SingleSelection
        )

        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.table.setAlternatingRowColors(
            False
        )

        self.table.setShowGrid(
            False
        )

        self.table.verticalHeader().setVisible(
            False
        )

        self.table.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        header_view = self.table.horizontalHeader()

        header_view.setStretchLastSection(
            True
        )

        for column in (
            0,
            4,
            5,
            6,
            7,
        ):
            header_view.setSectionResizeMode(
                column,
                QHeaderView.ResizeMode.ResizeToContents,
            )

        for column in (
            1,
            2,
            3,
        ):
            header_view.setSectionResizeMode(
                column,
                QHeaderView.ResizeMode.Stretch,
            )

        self.table.itemSelectionChanged.connect(
            self.on_order_selected
        )

        table_layout.addWidget(
            self.table
        )

        self.services_layout.addWidget(
            table_frame,
            1,
        )

        # -----------------------------------------------------
        # DETAIL
        # -----------------------------------------------------

        self.detail_frame = QFrame()

        self.detail_frame.setObjectName(
            "detailFrame"
        )

        self.detail_frame.setVisible(
            False
        )

        detail_layout = QVBoxLayout(
            self.detail_frame
        )

        detail_layout.setContentsMargins(
            20,
            16,
            20,
            16,
        )

        detail_layout.setSpacing(
            8
        )

        detail_header = QHBoxLayout()

        self.detail_title = QLabel()
        self.detail_title.setObjectName(
            "detailTitle"
        )

        self.detail_status = QLabel()
        self.detail_status.setObjectName(
            "detailStatus"
        )

        detail_header.addWidget(
            self.detail_title
        )

        detail_header.addStretch()

        detail_header.addWidget(
            self.detail_status
        )

        detail_layout.addLayout(
            detail_header
        )

        self.detail_client = QLabel()
        self.detail_client.setObjectName(
            "detailText"
        )

        self.detail_device = QLabel()
        self.detail_device.setObjectName(
            "detailText"
        )

        self.detail_service = QLabel()
        self.detail_service.setObjectName(
            "detailText"
        )

        self.detail_financial = QLabel()
        self.detail_financial.setObjectName(
            "detailFinancial"
        )

        detail_layout.addWidget(
            self.detail_client
        )

        detail_layout.addWidget(
            self.detail_device
        )

        detail_layout.addWidget(
            self.detail_service
        )

        detail_layout.addWidget(
            self.detail_financial
        )

        self.detail_status_actions_frame = QFrame()

        self.detail_status_actions_frame.setObjectName(
            "statusActionsFrame"
        )

        self.detail_status_actions_frame.setVisible(False)

        self.detail_status_actions_layout = QHBoxLayout(
            self.detail_status_actions_frame
        )

        self.detail_status_actions_layout.setContentsMargins(
            0,
            4,
            0,
            2,
        )

        self.detail_status_actions_layout.setSpacing(
            8
        )

        detail_layout.addWidget(
            self.detail_status_actions_frame
        )

        detail_actions = QHBoxLayout()
        detail_actions.addStretch()

        self.open_expediente_button = GlassButton(
            "Abrir expediente",
            variant=GlassButton.PRIMARY,
        )

        self.open_expediente_button.setObjectName(
            "primaryDetailButton"
        )

        self.open_expediente_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.open_expediente_button.clicked.connect(
            self.open_expediente
        )

        detail_actions.addWidget(
            self.open_expediente_button
        )

        self.detail_close_button = GlassButton(
            "Cerrar detalle",
            variant=GlassButton.SECONDARY,
        )

        self.detail_close_button.setObjectName(
            "secondaryButton"
        )

        self.detail_close_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.detail_close_button.clicked.connect(
            self.close_detail
        )

        detail_actions.addWidget(
            self.detail_close_button
        )

        detail_layout.addLayout(
            detail_actions
        )

        self.services_layout.addWidget(
            self.detail_frame
        )

        # =====================================================
        # SUBPÁGINAS
        # =====================================================

        self.new_service_page = QWidget()

        self.new_service_layout = QVBoxLayout(
            self.new_service_page
        )

        self.new_service_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self.new_service_layout.setSpacing(
            0
        )

        self.expediente_page = QWidget()

        self.expediente_layout = QVBoxLayout(
            self.expediente_page
        )

        self.expediente_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self.expediente_layout.setSpacing(
            0
        )

        self.evidence_page = QWidget()

        self.evidence_layout = QVBoxLayout(
            self.evidence_page
        )

        self.evidence_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self.evidence_layout.setSpacing(
            0
        )

        self.timeline_page = QWidget()

        self.timeline_layout = QVBoxLayout(
            self.timeline_page
        )

        self.timeline_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        self.timeline_layout.setSpacing(
            0
        )

        self.pages.addWidget(
            self.services_page
        )

        self.pages.addWidget(
            self.new_service_page
        )

        self.pages.addWidget(
            self.expediente_page
        )

        self.pages.addWidget(
            self.evidence_page
        )

        self.pages.addWidget(
            self.timeline_page
        )

        self.pages.setCurrentWidget(
            self.services_page
        )

        self.apply_style()

    # =========================================================
    # HELPERS
    # =========================================================

    def get_device_label(self, device_id):
        if device_id is None:
            return "Equipo no especificado"

        device = get_device(
            device_id
        )

        if device is None:
            return "Equipo no disponible"

        code = format_device_code(
            device.client_device_number
        )

        brand = device.brand.strip()
        model = device.model.strip()

        if brand and model:
            description = f"{brand} {model}"
        elif model:
            description = model
        elif brand:
            description = brand
        else:
            description = "Equipo sin descripción"

        return f"{code} · {description}"

    def get_client_label(
        self,
        client_id,
        customer_name="",
    ):
        customer_name = customer_name.strip()

        if client_id is None:
            return customer_name or "Cliente ocasional"

        client = get_client(
            client_id
        )

        if client is None:
            return customer_name or "Cliente no disponible"

        code = format_client_code(
            client.client_number
        )

        name = (
            client.name.strip()
            or customer_name
            or "Cliente sin nombre"
        )

        return f"{code} · {name}"

    # =========================================================
    # LOAD / SEARCH
    # =========================================================

    def load_orders(self):
        self.populate_table(
            get_service_orders()
        )

    def get_search_orders(self, text):
        text = text.strip()

        if not text:
            return get_service_orders()

        results = search(
            text,
            include_clients=False,
            include_devices=False,
            include_service_orders=True,
        )

        if not results:
            return []

        orders_by_id = {
            order.id: order
            for order in get_service_orders()
        }

        orders = []

        for result in results:
            if result.result_type != "service_order":
                continue

            order = orders_by_id.get(
                result.record_id
            )

            if order is not None:
                orders.append(
                    order
                )

        return orders

    def populate_table(self, orders):
        self.table.blockSignals(
            True
        )

        self.table.setRowCount(
            0
        )

        for order in orders:
            row = self.table.rowCount()

            self.table.insertRow(
                row
            )

            customer = self.get_client_label(
                order.client_id,
                order.customer_name,
            )

            device = self.get_device_label(
                order.device_id
            )

            visual = get_status_visual(
                order.status
            )

            values = [
                format_order_code(
                    order.folio
                ),
                customer,
                device,
                order.failure_description,
                visual["label"],
                f"${order.price:,.2f}",
                f"${order.advance:,.2f}",
                f"${order.balance:,.2f}",
            ]

            for column, value in enumerate(
                values
            ):
                item = QTableWidgetItem(
                    str(value)
                )

                item.setFlags(
                    item.flags()
                    & ~Qt.ItemFlag.ItemIsEditable
                )

                if column == 0:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignLeft
                        | Qt.AlignmentFlag.AlignVCenter
                    )

                elif column == 7:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight
                        | Qt.AlignmentFlag.AlignVCenter
                    )

                else:
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignCenter
                        | Qt.AlignmentFlag.AlignVCenter
                    )

                self.table.setItem(
                    row,
                    column,
                    item,
                )

            status_item = self.table.item(
                row,
                4,
            )

            if status_item is not None:
                status_item.setData(
                    Qt.ItemDataRole.UserRole,
                    visual,
                )

                status_item.setText(
                    f"● {visual['label']}"
                )

                status_item.setToolTip(
                    f"Estado: {visual['label']}"
                )

                status_item.setForeground(
                    QColor(
                        visual["color"]
                    )
                )

            self.table.item(
                row,
                0,
            ).setData(
                Qt.ItemDataRole.UserRole,
                order.id,
            )

        self.table.blockSignals(
            False
        )

        self.close_detail()

    def on_search_changed(self, text):
        text = text.strip()

        if not text:
            orders = get_service_orders()
        else:
            orders = self.get_search_orders(
                text
            )

        active_filter = ""

        for button, status in self.filter_buttons:
            if button.isChecked():
                active_filter = status
                break

        if active_filter:
            orders = [
                order
                for order in orders
                if order.status == active_filter
            ]

        self.populate_table(
            orders
        )

    def set_status_filter(self, status):
        for button, button_status in self.filter_buttons:
            button.setChecked(
                button_status == status
            )

        search_text = self.search_input.text().strip()

        if search_text:
            orders = self.get_search_orders(
                search_text
            )
        else:
            orders = get_service_orders()

        if status:
            orders = [
                order
                for order in orders
                if order.status == status
            ]

        self.populate_table(
            orders
        )

    # =========================================================
    # SELECTION / DETAIL
    # =========================================================

    def on_order_selected(self):
        selected_items = self.table.selectedItems()

        if not selected_items:
            return

        row = selected_items[0].row()

        folio_item = self.table.item(
            row,
            0,
        )

        if folio_item is None:
            return

        order_id = folio_item.data(
            Qt.ItemDataRole.UserRole
        )

        if order_id is None:
            return

        selected_order = next(
            (
                order
                for order in get_service_orders()
                if order.id == order_id
            ),
            None,
        )

        if selected_order is None:
            return

        self.selected_order_id = selected_order.id

        self.detail_title.setText(
            format_order_code(
                selected_order.folio
            )
        )

        visual = get_status_visual(
            selected_order.status
        )

        self.detail_status.setText(
            visual["label"]
        )

        self.detail_status.setToolTip(
            f"Estado: {visual['label']}"
        )

        self.apply_detail_status_style(
            visual
        )

        customer = self.get_client_label(
            selected_order.client_id,
            selected_order.customer_name,
        )

        self.detail_client.setText(
            f"Cliente: {customer}"
        )

        self.detail_device.setText(
            f"Equipo: {self.get_device_label(selected_order.device_id)}"
        )

        self.detail_service.setText(
            f"Servicio solicitado: {selected_order.failure_description}"
        )

        self.detail_financial.setText(
            f"Cotización: ${selected_order.price:,.2f}    "
            f"Anticipo: ${selected_order.advance:,.2f}    "
            f"Saldo: ${selected_order.balance:,.2f}"
        )

        self.build_status_actions(
            selected_order.status
        )

        self.detail_status_actions_frame.setVisible(True)
        self.detail_frame.setVisible(
            True
        )

    def apply_detail_status_style(self, visual):
        status = visual["label"]

        if status in (
            STATUS_REGISTRADO,
            STATUS_ENTREGADO,
        ):
            background = "#EEE7FA"
            border = "#6C4AB6"
        else:
            background = "#FFFFFF"
            border = visual["color"]

        self.detail_status.setStyleSheet(
            f"""
            background-color: {background};
            color: {visual["color"]};
            border: 1px solid {border};
            border-radius: 8px;
            padding: 6px 10px;
            font-size: 11px;
            font-weight: 600;
            """
        )

    def build_status_actions(self, status):
        while self.detail_status_actions_layout.count():
            item = self.detail_status_actions_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        if status == STATUS_LISTO:
            deliver_button = GlassButton(
                "💳 Entregar / cobrar",
                variant=GlassButton.PRIMARY,
            )
            deliver_button.setMinimumHeight(36)
            deliver_button.setEnabled(
                has_permission(self.user, "services.payment.collect")
            )
            if not deliver_button.isEnabled():
                deliver_button.setToolTip("Tu rol no tiene permiso para cobrar reparaciones.")
            deliver_button.clicked.connect(self.open_repair_pos)
            self.detail_status_actions_layout.addWidget(deliver_button)

        for action in get_available_actions(status):
            if action == "CANCELAR":
                button = GlassButton(
                    self.get_action_button_text(action),
                    variant=GlassButton.DANGER,
                )
                button.setObjectName("dangerActionButton")
                button.setCursor(Qt.CursorShape.PointingHandCursor)
                button.setMinimumHeight(36)
                button.setEnabled(has_permission(self.user, "services.cancel"))
                if not button.isEnabled():
                    button.setToolTip("Tu rol no tiene permiso para cancelar expedientes.")
                button.clicked.connect(
                    lambda checked=False, value=action: self.execute_status_action(value)
                )
                self.detail_status_actions_layout.addWidget(button)
                continue

            if status == STATUS_LISTO and action == "INICIAR REPARACIÓN":
                button = GlassButton(
                    "📲 Avisar por WhatsApp",
                    variant=GlassButton.SUCCESS,
                )
                button.setToolTip(
                    "Enviar al cliente un mensaje por WhatsApp avisando que su equipo está listo"
                )
                button.clicked.connect(self.notify_ready_by_whatsapp)
                self.detail_status_actions_layout.addWidget(button)
                continue

            button = GlassButton(
                self.get_action_button_text(action),
                variant=self.get_action_button_variant(action),
            )
            button.setObjectName("stateGlassButton")
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setMinimumHeight(36)
            required_permission = (
                "services.mark_ready"
                if "LISTO" in str(action).upper()
                else "services.status.change"
            )
            button.setEnabled(has_permission(self.user, required_permission))
            if not button.isEnabled():
                button.setToolTip("Tu rol no tiene permiso para realizar esta acción.")
            button.clicked.connect(
                lambda checked=False, value=action: self.execute_status_action(value)
            )
            self.detail_status_actions_layout.addWidget(button)

        self.detail_status_actions_layout.addStretch()
    def get_action_button_text(self, action):
        return {
            "INICIAR DIAGNÓSTICO": "🔎 Iniciar diagnóstico",
            "SOLICITAR AUTORIZACIÓN": "⏳ Solicitar autorización",
            "INICIAR REPARACIÓN": "🔧 Iniciar reparación",
            "MARCAR LISTO": "✓ Marcar listo",
            "CANCELAR": "✕ Cancelar",
        }.get(
            action,
            action,
        )

    def get_action_button_object_name(self, action):
        if action == "CANCELAR":
            return "dangerActionButton"

        if action == "MARCAR LISTO":
            return "successActionButton"

        if action == "INICIAR REPARACIÓN":
            return "repairActionButton"

        return "statusActionButton"

    def get_action_button_variant(self, action):
        if action == "CANCELAR":
            return GlassButton.DANGER

        if action == "MARCAR LISTO":
            return GlassButton.SUCCESS

        return GlassButton.SECONDARY

    def notify_ready_by_whatsapp(self):
        if self.selected_order_id is None:
            return

        selected_order = next(
            (
                order
                for order in get_service_orders()
                if order.id == self.selected_order_id
            ),
            None,
        )

        if selected_order is None:
            return

        phone = ""
        if selected_order.client_id is not None:
            client = get_client(selected_order.client_id)
            if client is not None:
                phone = client.whatsapp or ""

        phone = "".join(
            character
            for character in phone
            if character.isdigit()
        )

        if not phone:
            GlassMessageBox.warning(
                self,
                "WhatsApp",
                "Este cliente no tiene un número de WhatsApp registrado.",
            )
            return

        if len(phone) == 10:
            phone = "52" + phone

        device = self.get_device_label(
            selected_order.device_id
        )

        message = (
            f"Hola {self.get_client_label(selected_order.client_id, selected_order.customer_name).split(' · ', 1)[-1]}, "
            f"te avisamos de eShokFix que tu equipo {device} "
            f"ya está listo para entrega. "
            f"Tu expediente es {format_order_code(selected_order.folio)}. "
            f"¡Gracias!"
        )

        url = QUrl(
            f"https://wa.me/{phone}?text={quote(message)}"
        )

        if not QDesktopServices.openUrl(url):
            GlassMessageBox.warning(
                self,
                "WhatsApp",
                "No se pudo abrir WhatsApp en este equipo.",
            )

    # =========================================================
    # STATUS ACTIONS
    # =========================================================

    def _ensure_action_permission(self, permission_key, action_label):
        if has_permission(self.user, permission_key):
            return True
        GlassMessageBox.warning(
            self, "Acción no permitida",
            f"Tu rol no tiene permiso para {action_label}. Solicita autorización al administrador.",
        )
        return False

    def open_repair_pos(self):
        if not self._ensure_action_permission('services.payment.collect', 'cobrar reparaciones'):
            return
        if self.selected_order_id is None:
            return

        # Guardamos el ID antes de refrescar la tabla. load_orders() llama
        # a populate_table(), que cierra el detalle y limpia selected_order_id.
        order_id = self.selected_order_id

        try:
            from app.views.repair_pos_view import RepairPOSDialog
            dialog = RepairPOSDialog(
                order_id,
                self,
                user=getattr(self, "user", None),
            )
            result = dialog.exec()

            # El POS es modal, pero la vista de Servicios debe quedar
            # inmediatamente habilitada y con el foco restaurado al cerrar.
            self.setEnabled(True)
            self.activateWindow()
            self.raise_()

            if result:
                self.load_orders()
                self.select_order_by_id(order_id)

                checkout_result = getattr(dialog, "checkout_result", None) or {}
                if checkout_result.get("continue_to_technical"):
                    from app.views.repair_technical_pos_view import RepairTechnicalPOSDialog
                    try:
                        technical_dialog = RepairTechnicalPOSDialog(
                            order_id,
                            checkout_result,
                            self,
                            user=getattr(self, "user", None),
                        )
                        technical_dialog.exec()
                    except Exception as technical_exc:
                        GlassMessageBox.critical(
                            self,
                            "POS Técnico",
                            f"No se pudo abrir el POS Técnico.\n\n{technical_exc}",
                        )
                    finally:
                        self.load_orders()
                        self.select_order_by_id(order_id)
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "POS Reparación",
                f"No se pudo abrir el POS de reparación.\n\n{exc}",
            )

    def open_new_repair_from_order(self, order_id):
        order = next(
            (item for item in get_service_orders() if item.id == order_id),
            None,
        )
        if order is None or order.status != STATUS_ENTREGADO:
            return
        self.open_new_service(prefill_order=order)

    def execute_status_action(self, action):
        is_cancel = str(action).strip().upper() == "CANCELAR"
        required_permission = "services.cancel" if is_cancel else "services.status.change"
        permission_label = "cancelar expedientes" if is_cancel else "cambiar estados de expedientes"
        if not self._ensure_action_permission(required_permission, permission_label):
            return
        if "LISTO" in str(action).upper() or "READY" in str(action).upper():
            if not self._ensure_action_permission("services.mark_ready", "marcar reparaciones como listas para entrega"):
                return
        if self.selected_order_id is None:
            return

        selected_order = next(
            (
                order
                for order in get_service_orders()
                if order.id == self.selected_order_id
            ),
            None,
        )

        if selected_order is None:
            return

        cancellation_reason = ""
        if is_cancel:
            cancellation_reason, accepted = QInputDialog.getMultiLineText(
                self,
                "Motivo de cancelación",
                "Indica por qué se cancela este expediente:",
            )
            cancellation_reason = cancellation_reason.strip()
            if not accepted:
                return
            if not cancellation_reason:
                GlassMessageBox.warning(
                    self, "Motivo obligatorio",
                    "Debes indicar un motivo para cancelar el expediente.",
                )
                return

        visual = get_status_visual(
            selected_order.status
        )

        target_visual = self.get_action_target_label(
            action
        )

        confirmation = GlassMessageBox.question(
            self,
            "Confirmar cambio de estado",
            (
                f"¿Deseas cambiar el estado de "
                f"{format_order_code(selected_order.folio)} "
                f"de {visual['label']} a {target_visual}?"
                + (f"\n\nMotivo: {cancellation_reason}" if is_cancel else "")
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        )

        if confirmation != QMessageBox.StandardButton.Yes:
            return

        try:
            updated_order = apply_service_order_action(
                selected_order.id,
                action,
                notes=(f"Cancelación: {cancellation_reason}" if is_cancel else ""),
                changed_by=(self.user or {}).get("id"),
            )

        except Exception as error:
            GlassMessageBox.critical(
                self,
                "No se pudo actualizar",
                (
                    "No fue posible cambiar el estado "
                    "del servicio.\n\n"
                    f"{error}"
                ),
            )

            return

        if updated_order is None:
            GlassMessageBox.warning(
                self,
                "No se pudo actualizar",
                "El servicio no pudo ser actualizado.",
            )

            return

        self.load_orders()

        self.select_order_by_id(
            updated_order.id
        )

    def get_action_target_label(self, action):
        return {
            "INICIAR DIAGNÓSTICO": STATUS_DIAGNOSTICO,
            "SOLICITAR AUTORIZACIÓN": STATUS_ESPERANDO_AUTORIZACION,
            "INICIAR REPARACIÓN": STATUS_EN_REPARACION,
            "MARCAR LISTO": STATUS_LISTO,
            "CANCELAR": STATUS_CANCELADO,
        }.get(
            action,
            action,
        )

    def select_order_by_id(self, order_id):
        for row in range(
            self.table.rowCount()
        ):
            item = self.table.item(
                row,
                0,
            )

            if (
                item is not None
                and item.data(
                    Qt.ItemDataRole.UserRole
                ) == order_id
            ):
                self.table.selectRow(
                    row
                )

                return

    def close_detail(self):
        self.selected_order_id = None

        self.detail_frame.setVisible(
            False
        )

        while self.detail_status_actions_layout.count():
            item = self.detail_status_actions_layout.takeAt(
                0
            )

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

        self.table.clearSelection()

        self.detail_status_actions_frame.setVisible(False)

    # =========================================================
    # EXPEDIENTE
    # =========================================================

    def open_expediente_by_id(self, order_id):
        """Abre directamente un expediente desde otro módulo."""
        if order_id is None:
            return

        self.selected_order_id = int(order_id)

        if self._evidence_view is not None:
            self.close_evidence()

        if self._expediente_view is not None:
            self.expediente_layout.removeWidget(
                self._expediente_view
            )
            self._expediente_view.deleteLater()
            self._expediente_view = None

        self._expediente_view = ExpedienteView(
            self.selected_order_id,
            self.expediente_page,
            user=self.user,
        )
        self.expediente_layout.addWidget(
            self._expediente_view
        )

        self._expediente_view.back_requested.connect(
            self.close_expediente
        )
        self._expediente_view.evidence_requested.connect(
            self.open_evidence
        )
        self._expediente_view.timeline_requested.connect(
            self.open_timeline
        )
        self._expediente_view.new_repair_requested.connect(
            self.open_new_repair_from_order
        )

        self.pages.setCurrentWidget(
            self.expediente_page
        )

    def open_expediente(self):
        if self.selected_order_id is None:
            return

        if self._evidence_view is not None:
            self.close_evidence()

        if self._expediente_view is not None:
            self.expediente_layout.removeWidget(
                self._expediente_view
            )

            self._expediente_view.deleteLater()

            self._expediente_view = None

        self._expediente_view = ExpedienteView(
            self.selected_order_id,
            self.expediente_page,
            user=self.user,
        )

        self.expediente_layout.addWidget(
            self._expediente_view
        )

        self._expediente_view.back_requested.connect(
            self.close_expediente
        )

        self._expediente_view.evidence_requested.connect(
            self.open_evidence
        )
        self._expediente_view.timeline_requested.connect(
            self.open_timeline
        )
        self._expediente_view.new_repair_requested.connect(
            self.open_new_repair_from_order
        )

        self.pages.setCurrentWidget(
            self.expediente_page
        )

    def close_expediente(self):
        if self._evidence_view is not None:
            self.close_evidence()

        if self._expediente_view is not None:
            self.expediente_layout.removeWidget(
                self._expediente_view
            )

            self._expediente_view.deleteLater()

            self._expediente_view = None

        self.pages.setCurrentWidget(
            self.services_page
        )

        self.load_orders()

    # =========================================================
    # LÍNEA DE TIEMPO
    # =========================================================

    def open_timeline(self):
        if self.selected_order_id is None:
            return

        if self._evidence_view is not None:
            self.close_evidence()

        if self._timeline_view is not None:
            self.timeline_layout.removeWidget(
                self._timeline_view
            )

            self._timeline_view.deleteLater()
            self._timeline_view = None

        self._timeline_view = TimelineView(
            self.selected_order_id,
            self.timeline_page,
        )

        self.timeline_layout.addWidget(
            self._timeline_view
        )

        self._timeline_view.back_requested.connect(
            self.close_timeline
        )

        self.pages.setCurrentWidget(
            self.timeline_page
        )

    def close_timeline(self):
        if self._timeline_view is not None:
            self.timeline_layout.removeWidget(
                self._timeline_view
            )

            self._timeline_view.deleteLater()
            self._timeline_view = None

        self.pages.setCurrentWidget(
            self.expediente_page
        )

    # =========================================================
    # EVIDENCIA
    # =========================================================

    def open_evidence(self):
        if self.selected_order_id is None:
            return

        if self._evidence_view is not None:
            self.evidence_layout.removeWidget(
                self._evidence_view
            )

            self._evidence_view.deleteLater()

            self._evidence_view = None

        self._evidence_view = EvidenceView(
            self.selected_order_id,
            self.evidence_page,
            user=self.user,
        )

        self.evidence_layout.addWidget(
            self._evidence_view
        )

        self._evidence_view.back_requested.connect(
            self.close_evidence
        )

        self.pages.setCurrentWidget(
            self.evidence_page
        )

    def close_evidence(self):
        if self._evidence_view is not None:
            self.evidence_layout.removeWidget(
                self._evidence_view
            )

            self._evidence_view.deleteLater()

            self._evidence_view = None

        self.pages.setCurrentWidget(
            self.expediente_page
        )

    # =========================================================
    # NUEVO EXPEDIENTE
    # =========================================================

    def open_new_service(self, prefill_order=None):
        if not self._ensure_action_permission("services.create", "crear expedientes de reparación"):
            return
        if self._service_form is not None:
            return

        self.close_detail()

        self._service_form = NewServiceView(
            self.new_service_page,
            user=self.user,
        )

        if prefill_order is not None:
            try:
                self._service_form.prefill_from_order(prefill_order)
            except Exception as exc:
                GlassMessageBox.critical(
                    self,
                    "Nuevo expediente",
                    f"No se pudo preparar el nuevo expediente.\n\n{exc}",
                )
                self._service_form.deleteLater()
                self._service_form = None
                self.pages.setCurrentWidget(self.services_page)
                return

        self.new_service_layout.addWidget(
            self._service_form
        )

        self.pages.setCurrentWidget(
            self.new_service_page
        )

        self._service_form.finished.connect(
            self.close_new_service
        )

        self._service_form.cancelled.connect(
            self.cancel_new_service
        )

    def close_new_service(self):
        self.restore_services_view(
            reload_orders=True
        )

    def cancel_new_service(self):
        self.restore_services_view(
            reload_orders=False
        )

    def restore_services_view(
        self,
        reload_orders=False,
    ):
        if self._service_form is not None:
            self.new_service_layout.removeWidget(
                self._service_form
            )

            self._service_form.deleteLater()

            self._service_form = None

        self.pages.setCurrentWidget(
            self.services_page
        )

        if reload_orders:
            self.load_orders()

    # =========================================================
    # STYLE
    # =========================================================

    def apply_style(self):
        self.setStyleSheet(
            """
            #servicesPages {
                background: transparent;
                border: none;
            }

            #pageTitle {
                color: #292631;
                font-size: 26px;
                font-weight: 700;
            }

            #primaryButton {
                background-color: #6C4AB6;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 0 20px;
                font-size: 13px;
                font-weight: 600;
            }

            #primaryButton:hover {
                background-color: #5F3FA6;
            }

            #primaryButton:pressed {
                background-color: #51368F;
            }

            #searchFrame {
                background-color: #FFFFFF;
                border: 1px solid #E7E4EC;
                border-radius: 12px;
            }

            #searchIcon {
                color: #8D8797;
                font-size: 18px;
                min-width: 22px;
            }

            #serviceSearch {
                background-color: transparent;
                border: none;
                color: #39343F;
                font-size: 13px;
                padding: 7px 4px;
            }

            #serviceSearch:focus {
                border: none;
            }

            #filterButton {
                background-color: #FFFFFF;
                color: #6B6572;
                border: 1px solid #E4E0E9;
                border-radius: 9px;
                padding: 7px 13px;
                font-size: 12px;
            }

            #filterButton:hover {
                background-color: #F7F3FC;
                color: #6C4AB6;
                border-color: #D8CDED;
            }

            #filterButton:checked {
                background-color: #EEE7FA;
                color: #6C4AB6;
                border-color: #CDBDE8;
                font-weight: 600;
            }

            #tableFrame {
                background-color: #FFFFFF;
                border: 1px solid #ECEAF0;
                border-radius: 14px;
            }

            #servicesTable {
                background-color: #FFFFFF;
                border: none;
                border-radius: 14px;
                color: #4F4A56;
                font-size: 13px;
                selection-background-color: #E5D5F6;
                selection-color: #292631;
            }

            #servicesTable QHeaderView::section {
                background-color: #FAF9FC;
                color: #77717F;
                border: none;
                border-bottom: 1px solid #ECEAF0;
                padding: 11px 10px;
                font-size: 11px;
                font-weight: 600;
            }

            #servicesTable QTableWidget::item {
                border-bottom: 1px solid #F1EFF4;
                padding: 9px 8px;
            }

            #servicesTable QTableWidget::item:selected {
                background-color: #E5D5F6;
                color: #292631;
            }

            #detailFrame {
                background-color: #FFFFFF;
                border: 1px solid #E5DDF0;
                border-radius: 14px;
            }

            #detailTitle {
                color: #292631;
                font-size: 17px;
                font-weight: 700;
            }

            #detailStatus {
                background-color: #FFFFFF;
                color: #6C4AB6;
                border: 1px solid #6C4AB6;
                border-radius: 8px;
                padding: 6px 10px;
                font-size: 11px;
                font-weight: 600;
            }

            #detailText {
                color: #66606D;
                font-size: 12px;
            }

            #detailFinancial {
                color: #6C4AB6;
                font-size: 13px;
                font-weight: 600;
            }

            #statusActionsFrame {
                background-color: #FAF9FC;
                border: 1px solid #ECE7F2;
                border-radius: 10px;
            }

            #statusActionButton {
                background-color: #FFFFFF;
                color: #6C4AB6;
                border: 1px solid #D8CDED;
                border-radius: 9px;
                padding: 7px 13px;
                font-size: 12px;
                font-weight: 600;
            }

            #statusActionButton:hover {
                background-color: #F7F3FC;
                border-color: #BFA9DF;
            }

            #statusActionButton:pressed {
                background-color: #EEE7FA;
            }

            #repairActionButton {
                background-color: #6C4AB6;
                color: #FFFFFF;
                border: none;
                border-radius: 9px;
                padding: 7px 13px;
                font-size: 12px;
                font-weight: 600;
            }

            #repairActionButton:hover {
                background-color: #5F3FA6;
            }

            #repairActionButton:pressed {
                background-color: #51368F;
            }

            #successActionButton {
                background-color: #2E9B5B;
                color: #FFFFFF;
                border: none;
                border-radius: 9px;
                padding: 7px 13px;
                font-size: 12px;
                font-weight: 600;
            }

            #successActionButton:hover {
                background-color: #27864E;
            }

            #successActionButton:pressed {
                background-color: #216F41;
            }

            #deliverActionButton {
                background-color: #8E6CCF;
                color: #FFFFFF;
                border: none;
                border-radius: 9px;
                padding: 7px 13px;
                font-size: 12px;
                font-weight: 600;
            }

            #deliverActionButton:hover {
                background-color: #7D5EBA;
            }

            #deliverActionButton:pressed {
                background-color: #6B50A0;
            }

            #dangerActionButton {
                background-color: #FFFFFF;
                color: #C94A4A;
                border: 1px solid #E4BABA;
                border-radius: 9px;
                padding: 7px 13px;
                font-size: 12px;
                font-weight: 600;
            }

            #dangerActionButton:hover {
                background-color: #FDF1F1;
                border-color: #D99191;
            }

            #dangerActionButton:pressed {
                background-color: #F8E4E4;
            }

            #primaryDetailButton {
                background-color: #6C4AB6;
                color: #FFFFFF;
                border: none;
                border-radius: 9px;
                padding: 8px 16px;
                font-size: 12px;
                font-weight: 600;
            }

            #primaryDetailButton:hover {
                background-color: #5F3FA6;
            }

            #primaryDetailButton:pressed {
                background-color: #51368F;
            }

            #secondaryButton {
                background-color: #FFFFFF;
                color: #6C4AB6;
                border: 1px solid #D8CDED;
                border-radius: 9px;
                padding: 8px 14px;
                font-size: 12px;
            }

            #secondaryButton:hover {
                background-color: #F7F3FC;
            }
            """
        )