from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHeaderView,
    QHBoxLayout,
    QLabel,
    QLineEdit,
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
from app.services.service_order_service import (
    get_service_orders,
    STATUS_RECIBIDO,
    STATUS_DIAGNOSTICO,
    STATUS_ESPERANDO_AUTORIZACION,
    STATUS_EN_REPARACION,
    STATUS_LISTO,
    STATUS_ENTREGADO,
    STATUS_CANCELADO,
)
from app.services.search_service import search

from app.views.new_service_view import NewServiceView
from app.views.expediente_view import ExpedienteView


class ServicesView(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.selected_order_id = None
        self._service_form = None
        self._expediente_view = None

        self.build_ui()
        self.load_orders()

    def build_ui(self):

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(35, 30, 35, 30)
        self.main_layout.setSpacing(0)

        # ============================================================
        # CONTENEDOR PRINCIPAL
        # ============================================================

        self.pages = QStackedWidget()
        self.pages.setObjectName("servicesPages")

        self.main_layout.addWidget(self.pages)

        # ============================================================
        # PAGINA DE SERVICIOS
        # ============================================================

        self.services_page = QWidget()
        self.services_layout = QVBoxLayout(self.services_page)
        self.services_layout.setContentsMargins(0, 0, 0, 0)
        self.services_layout.setSpacing(18)

        # ------------------------------------------------------------
        # ENCABEZADO
        # ------------------------------------------------------------

        header = QHBoxLayout()
        header.setSpacing(12)

        self.title_label = QLabel("Servicios")
        self.title_label.setObjectName("pageTitle")

        header.addWidget(self.title_label)
        header.addStretch()

        self.new_button = QPushButton("+ Nuevo expediente")
        self.new_button.setObjectName("primaryButton")
        self.new_button.setCursor(Qt.PointingHandCursor)
        self.new_button.setMinimumHeight(42)
        self.new_button.clicked.connect(self.open_new_service)

        header.addWidget(self.new_button)

        self.services_layout.addLayout(header)

        # ------------------------------------------------------------
        # BÚSQUEDA
        # ------------------------------------------------------------

        search_frame = QFrame()
        search_frame.setObjectName("searchFrame")

        search_layout = QHBoxLayout(search_frame)
        search_layout.setContentsMargins(14, 8, 14, 8)
        search_layout.setSpacing(10)

        search_icon = QLabel("🔎")
        search_icon.setObjectName("searchIcon")

        self.search_input = QLineEdit()
        self.search_input.setObjectName("serviceSearch")
        self.search_input.setPlaceholderText(
            "Buscar folio, cliente, teléfono, IMEI, serie o servicio..."
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self.on_search_changed)

        search_layout.addWidget(search_icon)
        search_layout.addWidget(self.search_input)

        self.services_layout.addWidget(search_frame)

        # ------------------------------------------------------------
        # FILTROS
        # ------------------------------------------------------------

        filters_layout = QHBoxLayout()
        filters_layout.setSpacing(8)

        self.filter_buttons = []

        filters = [
            ("Todos", ""),
            ("Recibidos", STATUS_RECIBIDO),
            ("Diagnóstico", STATUS_DIAGNOSTICO),
            (
                "Esperando autorización",
                STATUS_ESPERANDO_AUTORIZACION,
            ),
            ("En reparación", STATUS_EN_REPARACION),
            ("Listos", STATUS_LISTO),
            ("Entregados", STATUS_ENTREGADO),
            ("Cancelados", STATUS_CANCELADO),
        ]

        for text, status in filters:

            button = QPushButton(text)
            button.setObjectName("filterButton")
            button.setCursor(Qt.PointingHandCursor)
            button.setCheckable(True)

            if status == "":
                button.setChecked(True)

            button.clicked.connect(
                lambda checked=False, value=status:
                self.set_status_filter(value)
            )

            filters_layout.addWidget(button)
            self.filter_buttons.append((button, status))

        filters_layout.addStretch()

        self.services_layout.addLayout(filters_layout)

        # ------------------------------------------------------------
        # TABLA
        # ------------------------------------------------------------

        table_frame = QFrame()
        table_frame.setObjectName("tableFrame")

        table_layout = QVBoxLayout(table_frame)
        table_layout.setContentsMargins(0, 0, 0, 0)

        self.table = QTableWidget()
        self.table.setObjectName("servicesTable")

        self.table.setColumnCount(8)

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

        self.table.setAlternatingRowColors(False)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setVisible(False)

        self.table.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding,
        )

        header_view = self.table.horizontalHeader()

        header_view.setStretchLastSection(True)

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
            QHeaderView.ResizeMode.Stretch,
        )

        header_view.setSectionResizeMode(
            3,
            QHeaderView.ResizeMode.Stretch,
        )

        header_view.setSectionResizeMode(
            4,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header_view.setSectionResizeMode(
            5,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header_view.setSectionResizeMode(
            6,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        header_view.setSectionResizeMode(
            7,
            QHeaderView.ResizeMode.ResizeToContents,
        )

        self.table.itemSelectionChanged.connect(
            self.on_order_selected
        )

        table_layout.addWidget(self.table)

        self.services_layout.addWidget(
            table_frame,
            1,
        )

        # ------------------------------------------------------------
        # DETALLE
        # ------------------------------------------------------------

        self.detail_frame = QFrame()
        self.detail_frame.setObjectName("detailFrame")
        self.detail_frame.setVisible(False)

        detail_layout = QVBoxLayout(self.detail_frame)
        detail_layout.setContentsMargins(20, 16, 20, 16)
        detail_layout.setSpacing(8)

        detail_header = QHBoxLayout()

        self.detail_title = QLabel()
        self.detail_title.setObjectName("detailTitle")

        self.detail_status = QLabel()
        self.detail_status.setObjectName("detailStatus")

        detail_header.addWidget(self.detail_title)
        detail_header.addStretch()
        detail_header.addWidget(self.detail_status)

        detail_layout.addLayout(detail_header)

        self.detail_client = QLabel()
        self.detail_client.setObjectName("detailText")

        self.detail_device = QLabel()
        self.detail_device.setObjectName("detailText")

        self.detail_service = QLabel()
        self.detail_service.setObjectName("detailText")

        self.detail_financial = QLabel()
        self.detail_financial.setObjectName("detailFinancial")

        detail_layout.addWidget(self.detail_client)
        detail_layout.addWidget(self.detail_device)
        detail_layout.addWidget(self.detail_service)
        detail_layout.addWidget(self.detail_financial)

        detail_actions = QHBoxLayout()
        detail_actions.addStretch()

        self.open_expediente_button = QPushButton(
            "Abrir expediente"
        )

        self.open_expediente_button.setObjectName(
            "primaryDetailButton"
        )

        self.open_expediente_button.setCursor(
            Qt.PointingHandCursor
        )

        self.open_expediente_button.clicked.connect(
            self.open_expediente
        )

        detail_actions.addWidget(
            self.open_expediente_button
        )

        self.detail_close_button = QPushButton(
            "Cerrar detalle"
        )

        self.detail_close_button.setObjectName(
            "secondaryButton"
        )

        self.detail_close_button.setCursor(
            Qt.PointingHandCursor
        )

        self.detail_close_button.clicked.connect(
            self.close_detail
        )

        detail_actions.addWidget(
            self.detail_close_button
        )

        detail_layout.addLayout(detail_actions)

        self.services_layout.addWidget(
            self.detail_frame
        )

        # ============================================================
        # PAGINA DE NUEVO EXPEDIENTE
        # ============================================================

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

        self.new_service_layout.setSpacing(0)

        # ============================================================
        # PAGINA DE EXPEDIENTE
        # ============================================================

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

        self.expediente_layout.setSpacing(0)

        self.pages.addWidget(
            self.services_page
        )

        self.pages.addWidget(
            self.new_service_page
        )

        self.pages.addWidget(
            self.expediente_page
        )

        self.pages.setCurrentWidget(
            self.services_page
        )

        self.apply_style()

    # ================================================================
    # DATOS
    # ================================================================

    def get_device_label(self, device_id):

        if device_id is None:
            return "Equipo no especificado"

        device = get_device(device_id)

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

    def get_client_label(self, client_id, customer_name=""):

        customer_name = customer_name.strip()

        if client_id is None:
            return customer_name or "Cliente ocasional"

        client = get_client(client_id)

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

    def load_orders(self):

        orders = get_service_orders()

        self.populate_table(orders)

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
                orders.append(order)

        return orders

    def populate_table(self, orders):

        self.table.blockSignals(True)

        self.table.setRowCount(0)

        for order in orders:

            row = self.table.rowCount()

            self.table.insertRow(row)

            customer = self.get_client_label(
                order.client_id,
                order.customer_name,
            )

            device = self.get_device_label(
                order.device_id
            )

            values = [
                format_order_code(order.folio),
                customer,
                device,
                order.failure_description,
                order.status,
                f"${order.price:,.2f}",
                f"${order.advance:,.2f}",
                f"${order.balance:,.2f}",
            ]

            for column, value in enumerate(values):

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

            self.table.item(
                row,
                0,
            ).setData(
                Qt.ItemDataRole.UserRole,
                order.id,
            )

        self.table.blockSignals(False)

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

        self.populate_table(orders)

    def set_status_filter(self, status):

        for button, button_status in self.filter_buttons:

            button.setChecked(
                button_status == status
            )

        search_text = (
            self.search_input.text().strip()
        )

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

        self.populate_table(orders)

    # ================================================================
    # DETALLE
    # ================================================================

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

        orders = get_service_orders()

        selected_order = next(
            (
                order
                for order in orders
                if order.id == order_id
            ),
            None,
        )

        if selected_order is None:
            return

        self.selected_order_id = selected_order.id

        self.detail_title.setText(
            format_order_code(selected_order.folio)
        )

        self.detail_status.setText(
            selected_order.status
        )

        customer = self.get_client_label(
            selected_order.client_id,
            selected_order.customer_name,
        )

        self.detail_client.setText(
            f"Cliente: {customer}"
        )

        device = self.get_device_label(
            selected_order.device_id
        )

        self.detail_device.setText(
            f"Equipo: {device}"
        )

        self.detail_service.setText(
            "Servicio solicitado: "
            f"{selected_order.failure_description}"
        )

        self.detail_financial.setText(
            f"Cotización: ${selected_order.price:,.2f}    "
            f"Anticipo: ${selected_order.advance:,.2f}    "
            f"Saldo: ${selected_order.balance:,.2f}"
        )

        self.detail_frame.setVisible(True)

    def close_detail(self):

        self.selected_order_id = None

        self.detail_frame.setVisible(False)

        self.table.clearSelection()

    # ================================================================
    # EXPEDIENTE
    # ================================================================

    def open_expediente(self):

        if self.selected_order_id is None:
            return

        if self._expediente_view is not None:
            self.expediente_layout.removeWidget(
                self._expediente_view
            )

            self._expediente_view.deleteLater()

            self._expediente_view = None

        self._expediente_view = ExpedienteView(
            self.selected_order_id,
            self.expediente_page,
        )

        self.expediente_layout.addWidget(
            self._expediente_view
        )

        self._expediente_view.back_requested.connect(
            self.close_expediente
        )

        self.pages.setCurrentWidget(
            self.expediente_page
        )

    def close_expediente(self):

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

    # ================================================================
    # NUEVO EXPEDIENTE
    # ================================================================

    def open_new_service(self):

        if self._service_form is not None:
            return

        self.close_detail()

        self._service_form = NewServiceView(
            self.new_service_page
        )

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

    # ================================================================
    # ESTILO
    # ================================================================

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
                selection-background-color: #F0EAF8;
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
                background-color: #F0EAF8;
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
                background-color: #EEE7FA;
                color: #6C4AB6;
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