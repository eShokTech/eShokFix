from PySide6.QtCore import Qt, QPointF
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QRadioButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from app.database.database import get_connection
from app.services.auth_service import hash_password


class ProgressWave(QWidget):
    """Barra de progreso visual con línea ondulada."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.current_step = 0

        self.setFixedHeight(34)
        self.setMinimumWidth(260)
        self.setMaximumWidth(340)

    def set_step(self, step):
        self.current_step = step
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        width = self.width()
        center_y = 16

        left = 22
        right = width - 22

        positions = []

        for index in range(4):
            x = left + (
                (right - left) * index / 3
            )
            positions.append(x)

        # ============================================================
        # LÍNEA BASE
        # ============================================================

        pen = QPen()
        pen.setWidth(2)
        pen.setColor(
            self.palette().mid().color()
        )

        painter.setPen(pen)

        previous_x = positions[0]

        for index in range(1, 4):
            current_x = positions[index]

            path_points = []

            steps = 24

            for step in range(steps + 1):
                ratio = step / steps

                x = (
                    previous_x
                    + (current_x - previous_x) * ratio
                )

                y = (
                    center_y
                    + 2.5
                    * (
                        1
                        if (step // 6) % 2 == 0
                        else -1
                    )
                )

                path_points.append(
                    QPointF(x, y)
                )

            for point_index in range(
                len(path_points) - 1
            ):
                painter.drawLine(
                    path_points[point_index],
                    path_points[point_index + 1],
                )

            previous_x = current_x

        # ============================================================
        # LÍNEA DE PROGRESO
        # ============================================================

        progress_pen = QPen()
        progress_pen.setWidth(3)
        progress_pen.setColor(
            self.palette().highlight().color()
        )

        painter.setPen(progress_pen)

        for index in range(
            min(self.current_step, 2) + 1
        ):
            if index >= 3:
                break

            start_x = positions[index]
            end_x = positions[index + 1]

            path_points = []

            steps = 24

            for step in range(steps + 1):
                ratio = step / steps

                x = (
                    start_x
                    + (end_x - start_x) * ratio
                )

                y = (
                    center_y
                    + 2.5
                    * (
                        1
                        if (step // 6) % 2 == 0
                        else -1
                    )
                )

                path_points.append(
                    QPointF(x, y)
                )

            for point_index in range(
                len(path_points) - 1
            ):
                painter.drawLine(
                    path_points[point_index],
                    path_points[point_index + 1],
                )

        # ============================================================
        # PUNTOS
        # ============================================================

        for index, x in enumerate(positions):
            if index <= self.current_step:
                painter.setPen(
                    QPen(
                        self.palette().highlight().color(),
                        2,
                    )
                )

                painter.setBrush(
                    self.palette().highlight().color()
                )

            else:
                painter.setPen(
                    QPen(
                        self.palette().mid().color(),
                        2,
                    )
                )

                painter.setBrush(
                    self.palette().base()
                )

            painter.drawEllipse(
                QPointF(x, center_y),
                6,
                6,
            )


class SetupDialog(QDialog):
    """Configuración inicial de eShokFix."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setup_completed = False
        self.current_step = 0

        self.setWindowTitle(
            "Configuración inicial - eShokFix"
        )

        self.setFixedSize(520, 650)
        self.setMinimumSize(520, 650)
        self.setMaximumSize(520, 650)

        self.setWindowFlag(
            Qt.MSWindowsFixedSizeDialogHint,
            True,
        )

        self.setModal(True)

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            40,
            30,
            40,
            30,
        )

        layout.setSpacing(10)

        # ============================================================
        # ENCABEZADO
        # ============================================================

        logo = QLabel("eShokFix")
        logo.setObjectName("setupLogo")
        logo.setAlignment(Qt.AlignCenter)

        subtitle = QLabel(
            "Configuración inicial"
        )
        subtitle.setObjectName("setupSubtitle")
        subtitle.setAlignment(Qt.AlignCenter)

        layout.addWidget(logo)
        layout.addWidget(subtitle)

        layout.addSpacing(10)

        # ============================================================
        # PROGRESO
        # ============================================================

        progress_container = QHBoxLayout()
        progress_container.setContentsMargins(
            55,
            0,
            55,
            0,
        )

        self.progress_wave = ProgressWave()

        progress_container.addWidget(
            self.progress_wave,
            0,
            Qt.AlignCenter,
        )

        layout.addLayout(progress_container)

        layout.addSpacing(8)

        # ============================================================
        # CONTENEDOR DE PÁGINAS
        # ============================================================

        self.pages = QStackedWidget()
        self.pages.setObjectName(
            "setupPages"
        )

        self.business_page = (
            self.create_business_page()
        )

        self.currency_page = (
            self.create_currency_page()
        )

        self.payment_page = (
            self.create_payment_page()
        )

        self.admin_page = (
            self.create_admin_page()
        )

        self.pages.addWidget(
            self.business_page
        )

        self.pages.addWidget(
            self.currency_page
        )

        self.pages.addWidget(
            self.payment_page
        )

        self.pages.addWidget(
            self.admin_page
        )

        layout.addWidget(self.pages)

        # ============================================================
        # BOTONES
        # ============================================================

        buttons_layout = QHBoxLayout()
        buttons_layout.setSpacing(10)

        self.cancel_button = QPushButton(
            "Cancelar"
        )

        self.cancel_button.setObjectName(
            "secondaryButton"
        )

        self.cancel_button.setCursor(
            Qt.PointingHandCursor
        )

        self.back_button = QPushButton(
            "Atrás"
        )

        self.back_button.setObjectName(
            "secondaryButton"
        )

        self.back_button.setCursor(
            Qt.PointingHandCursor
        )

        self.back_button.hide()

        self.next_button = QPushButton(
            "Siguiente"
        )

        self.next_button.setObjectName(
            "primaryButton"
        )

        self.next_button.setCursor(
            Qt.PointingHandCursor
        )

        self.next_button.setDefault(
            True
        )

        self.cancel_button.clicked.connect(
            self.cancel_setup
        )

        self.back_button.clicked.connect(
            self.previous_step
        )

        self.next_button.clicked.connect(
            self.next_step
        )

        buttons_layout.addWidget(
            self.cancel_button
        )

        buttons_layout.addWidget(
            self.back_button
        )

        buttons_layout.addStretch()

        buttons_layout.addWidget(
            self.next_button
        )

        layout.addLayout(
            buttons_layout
        )

        # ============================================================
        # PIE
        # ============================================================

        footer = QLabel(
            "Los datos podrán modificarse posteriormente desde Configuración."
        )

        footer.setObjectName(
            "setupFooter"
        )

        footer.setAlignment(
            Qt.AlignCenter
        )

        footer.setWordWrap(True)

        layout.addWidget(footer)

        # ============================================================
        # ESTILO
        # ============================================================

        self.setStyleSheet(
            """
            QDialog {
                background-color: #F7F7FA;
            }

            #setupLogo {
                color: #6C4AB6;
                font-size: 32px;
                font-weight: 700;
            }

            #setupSubtitle {
                color: #9994A5;
                font-size: 12px;
            }

            #setupPages {
                background-color: transparent;
                border: none;
            }

            #setupCard {
                background-color: #FFFFFF;
                border: 1px solid #ECEAF0;
                border-radius: 14px;
            }

            #setupTitle {
                color: #292631;
                font-size: 20px;
                font-weight: 700;
            }

            #setupDescription {
                color: #898391;
                font-size: 12px;
            }

            #fieldLabel {
                color: #5F5A68;
                font-size: 12px;
                font-weight: 600;
            }

            #setupField {
                background-color: #FFFFFF;
                border: 1px solid #DCD8E5;
                border-radius: 9px;
                padding: 7px 11px;
                min-height: 18px;
                color: #292631;
                font-size: 13px;
            }

            #setupField:focus {
                border: 1px solid #6C4AB6;
            }

            QComboBox {
                background-color: #FFFFFF;
                border: 1px solid #DCD8E5;
                border-radius: 9px;
                padding: 7px 11px;
                min-height: 18px;
                color: #292631;
                font-size: 13px;
            }

            QComboBox:focus {
                border: 1px solid #6C4AB6;
            }

            QComboBox::drop-down {
                border: none;
                width: 28px;
            }

            QComboBox::down-arrow {
                width: 8px;
                height: 8px;
            }

            QRadioButton {
                color: #5F5A68;
                font-size: 13px;
                spacing: 10px;
                padding-right: 8px;
                background-color: transparent;
                border: none;
                min-width: 42px;
            }

            QRadioButton::indicator {
                width: 18px;
                height: 18px;
                border-radius: 9px;
            }

            QRadioButton::indicator:unchecked {
                background-color: #FFFFFF;
                border: 2px solid #CFCAD9;
            }

            QRadioButton::indicator:checked {
                background-color: #6C4AB6;
                border: 5px solid #FFFFFF;
            }

            QRadioButton:disabled {
                color: #B5B0BB;
            }

            QRadioButton::indicator:disabled {
                background-color: #F1EFF4;
                border: 2px solid #D9D5DF;
            }

            QCheckBox {
                color: #5F5A68;
                font-size: 13px;
                spacing: 8px;
            }

            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 5px;
                background-color: #FFFFFF;
                border: 2px solid #CFCAD9;
            }

            QCheckBox::indicator:checked {
                background-color: #6C4AB6;
                border: 2px solid #6C4AB6;
            }

            QCheckBox::indicator:disabled {
                background-color: #F1EFF4;
                border: 2px solid #D9D5DF;
            }

            #referenceFrame {
                background-color: #F8F6FC;
                border: 1px solid #E4DDF0;
                border-radius: 14px;
                min-height: 92px;
            }

            #referenceTitle {
                color: #6C4AB6;
                font-size: 13px;
                font-weight: 700;
            }

            #referenceText {
                color: #77717F;
                font-size: 12px;
            }

            #setupError {
                color: #B54848;
                font-size: 12px;
                min-height: 18px;
            }

            #primaryButton {
                background-color: #6C4AB6;
                border: none;
                border-radius: 9px;
                color: #FFFFFF;
                font-size: 13px;
                font-weight: 600;
                padding: 8px 18px;
                min-height: 20px;
            }

            #primaryButton:hover {
                background-color: #5D3FA1;
            }

            #primaryButton:pressed {
                background-color: #51368D;
            }

            #secondaryButton {
                background-color: #F3EFFB;
                border: none;
                border-radius: 9px;
                color: #6C4AB6;
                font-size: 13px;
                font-weight: 600;
                padding: 8px 18px;
                min-height: 20px;
            }

            #secondaryButton:hover {
                background-color: #E9DFF8;
            }

            #secondaryButton:pressed {
                background-color: #DED2F0;
            }

            #showPasswordButton {
                background-color: #F3EFFB;
                border: none;
                border-radius: 9px;
                color: #6C4AB6;
                font-size: 11px;
                font-weight: 600;
                padding: 8px 14px;
            }

            #showPasswordButton:hover {
                background-color: #E9DFF8;
            }

            #setupFooter {
                color: #AAA5B3;
                font-size: 11px;
            }
            """
        )

        self.update_progress()

    # ================================================================
    # PÁGINA 1: NEGOCIO
    # ================================================================

    def create_business_page(self):
        page = QFrame()
        page.setObjectName(
            "setupCard"
        )

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            25,
            22,
            25,
            22,
        )

        layout.setSpacing(9)

        title = QLabel(
            "Datos del negocio"
        )

        title.setObjectName(
            "setupTitle"
        )

        description = QLabel(
            "Información básica de tu negocio."
        )

        description.setObjectName(
            "setupDescription"
        )

        layout.addWidget(title)
        layout.addWidget(description)

        layout.addSpacing(8)

        business_label = QLabel(
            "Nombre del negocio"
        )

        business_label.setObjectName(
            "fieldLabel"
        )

        self.business_input = QLineEdit()

        self.business_input.setPlaceholderText(
            "Ej. Computech Reynosa"
        )

        self.business_input.setObjectName(
            "setupField"
        )

        self.business_input.setClearButtonEnabled(
            True
        )

        layout.addWidget(
            business_label
        )

        layout.addWidget(
            self.business_input
        )

        phone_label = QLabel(
            "Teléfono"
        )

        phone_label.setObjectName(
            "fieldLabel"
        )

        self.phone_input = QLineEdit()

        self.phone_input.setPlaceholderText(
            "Teléfono del negocio"
        )

        self.phone_input.setObjectName(
            "setupField"
        )

        layout.addWidget(
            phone_label
        )

        layout.addWidget(
            self.phone_input
        )

        whatsapp_label = QLabel(
            "WhatsApp"
        )

        whatsapp_label.setObjectName(
            "fieldLabel"
        )

        self.whatsapp_input = QLineEdit()

        self.whatsapp_input.setPlaceholderText(
            "WhatsApp del negocio"
        )

        self.whatsapp_input.setObjectName(
            "setupField"
        )

        layout.addWidget(
            whatsapp_label
        )

        layout.addWidget(
            self.whatsapp_input
        )

        address_label = QLabel(
            "Dirección"
        )

        address_label.setObjectName(
            "fieldLabel"
        )

        self.address_input = QLineEdit()

        self.address_input.setPlaceholderText(
            "Dirección del negocio"
        )

        self.address_input.setObjectName(
            "setupField"
        )

        layout.addWidget(
            address_label
        )

        layout.addWidget(
            self.address_input
        )

        city_label = QLabel(
            "Ciudad / Estado"
        )

        city_label.setObjectName(
            "fieldLabel"
        )

        self.city_state_input = QLineEdit()

        self.city_state_input.setPlaceholderText(
            "Ej. Reynosa, Tamaulipas"
        )

        self.city_state_input.setObjectName(
            "setupField"
        )

        layout.addWidget(
            city_label
        )

        layout.addWidget(
            self.city_state_input
        )

        layout.addStretch()

        self.business_error = QLabel("")

        self.business_error.setObjectName(
            "setupError"
        )

        self.business_error.setWordWrap(
            True
        )

        layout.addWidget(
            self.business_error
        )

        self.business_input.setFocus()

        return page

    # ================================================================
    # PÁGINA 2: MONEDA
    # ================================================================

    def create_currency_page(self):
        page = QFrame()

        page.setObjectName(
            "setupCard"
        )

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            25,
            22,
            25,
            22,
        )

        layout.setSpacing(9)

        title = QLabel("Moneda")

        title.setObjectName(
            "setupTitle"
        )

        description = QLabel(
            "Define la moneda principal y si aceptarás dólares."
        )

        description.setObjectName(
            "setupDescription"
        )

        layout.addWidget(title)
        layout.addWidget(description)

        layout.addSpacing(8)

        currency_label = QLabel(
            "Moneda principal"
        )

        currency_label.setObjectName(
            "fieldLabel"
        )

        self.currency_combo = QComboBox()

        self.currency_combo.setObjectName(
            "setupField"
        )

        currencies = [
            ("MXN", "Peso mexicano"),
            ("USD", "Dólar estadounidense"),
            ("ARS", "Peso argentino"),
            ("BOB", "Boliviano"),
            ("BRL", "Real brasileño"),
            ("CLP", "Peso chileno"),
            ("COP", "Peso colombiano"),
            ("CRC", "Colón costarricense"),
            ("CUP", "Peso cubano"),
            ("DOP", "Peso dominicano"),
            ("GTQ", "Quetzal guatemalteco"),
            ("HNL", "Lempira hondureño"),
            ("NIO", "Córdoba nicaragüense"),
            ("PAB", "Balboa panameño"),
            ("PEN", "Sol peruano"),
            ("PYG", "Guaraní paraguayo"),
            ("UYU", "Peso uruguayo"),
            ("VES", "Bolívar venezolano"),
        ]

        for code, name in currencies:
            self.currency_combo.addItem(
                f"{name} ({code})",
                code,
            )

        self.currency_combo.currentIndexChanged.connect(
            self.currency_changed
        )

        layout.addWidget(
            currency_label
        )

        layout.addWidget(
            self.currency_combo
        )

        layout.addSpacing(6)

        usd_label = QLabel(
            "¿Aceptas USD?"
        )

        usd_label.setObjectName(
            "fieldLabel"
        )

        layout.addWidget(
            usd_label
        )

        usd_row = QHBoxLayout()

        usd_row.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        usd_row.setSpacing(14)

        self.usd_yes = QRadioButton(
            "Sí"
        )

        self.usd_no = QRadioButton(
            "No"
        )

        self.usd_yes.setChecked(
            False
        )

        self.usd_no.setChecked(
            True
        )

        usd_row.addWidget(
            self.usd_yes
        )

        usd_row.addWidget(
            self.usd_no
        )

        usd_row.addStretch()

        layout.addLayout(
            usd_row
        )

        self.usd_yes.toggled.connect(
            self.toggle_exchange_rate
        )

        layout.addSpacing(8)

        # ============================================================
        # REFERENCIA OFICIAL
        # ============================================================

        self.reference_frame = QFrame()

        self.reference_frame.setObjectName(
            "referenceFrame"
        )

        reference_layout = QVBoxLayout(
            self.reference_frame
        )

        reference_layout.setContentsMargins(
            18,
            15,
            18,
            15,
        )

        reference_layout.setSpacing(5)

        reference_title = QLabel(
            "Referencia oficial de hoy"
        )

        reference_title.setObjectName(
            "referenceTitle"
        )

        self.reference_text = QLabel(
            "Se consultará al iniciar el día."
        )

        self.reference_text.setObjectName(
            "referenceText"
        )

        self.reference_text.setWordWrap(
            True
        )

        reference_layout.addWidget(
            reference_title
        )

        reference_layout.addWidget(
            self.reference_text
        )

        layout.addWidget(
            self.reference_frame
        )

        layout.addSpacing(7)

        self.exchange_label = QLabel(
            "Tipo de cambio del negocio"
        )

        self.exchange_label.setObjectName(
            "fieldLabel"
        )

        layout.addWidget(
            self.exchange_label
        )

        self.exchange_input = QLineEdit()

        self.exchange_input.setPlaceholderText(
            "Ej. 18.50"
        )

        self.exchange_input.setObjectName(
            "setupField"
        )

        self.exchange_input.setEnabled(
            False
        )

        layout.addWidget(
            self.exchange_input
        )

        self.currency_error = QLabel("")

        self.currency_error.setObjectName(
            "setupError"
        )

        self.currency_error.setWordWrap(
            True
        )

        layout.addWidget(
            self.currency_error
        )

        layout.addStretch()

        return page

    # ================================================================
    # PÁGINA 3: PAGOS
    # ================================================================

    def create_payment_page(self):
        page = QFrame()

        page.setObjectName(
            "setupCard"
        )

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            25,
            22,
            25,
            22,
        )

        layout.setSpacing(10)

        title = QLabel(
            "Métodos de pago"
        )

        title.setObjectName(
            "setupTitle"
        )

        description = QLabel(
            "Selecciona los métodos que utilizarás."
        )

        description.setObjectName(
            "setupDescription"
        )

        layout.addWidget(title)
        layout.addWidget(description)

        layout.addSpacing(12)

        self.cash_check = QCheckBox(
            "Efectivo"
        )

        self.card_check = QCheckBox(
            "Tarjeta"
        )

        self.transfer_check = QCheckBox(
            "Transferencia"
        )

        self.cash_check.setChecked(
            True
        )

        self.card_check.setChecked(
            True
        )

        self.transfer_check.setChecked(
            True
        )

        layout.addWidget(
            self.cash_check
        )

        layout.addWidget(
            self.card_check
        )

        layout.addWidget(
            self.transfer_check
        )

        self.payment_error = QLabel("")

        self.payment_error.setObjectName(
            "setupError"
        )

        self.payment_error.setWordWrap(
            True
        )

        layout.addWidget(
            self.payment_error
        )

        layout.addStretch()

        return page

    # ================================================================
    # PÁGINA 4: ADMINISTRADOR
    # ================================================================

    def create_admin_page(self):
        page = QFrame()

        page.setObjectName(
            "setupCard"
        )

        layout = QVBoxLayout(page)

        layout.setContentsMargins(
            25,
            22,
            25,
            22,
        )

        layout.setSpacing(9)

        title = QLabel(
            "Administrador"
        )

        title.setObjectName(
            "setupTitle"
        )

        description = QLabel(
            "Crea las credenciales del administrador."
        )

        description.setObjectName(
            "setupDescription"
        )

        layout.addWidget(title)
        layout.addWidget(description)

        layout.addSpacing(8)

        username_label = QLabel(
            "Usuario administrador"
        )

        username_label.setObjectName(
            "fieldLabel"
        )

        self.username_input = QLineEdit()

        self.username_input.setText(
            "admin"
        )

        self.username_input.setObjectName(
            "setupField"
        )

        self.username_input.setClearButtonEnabled(
            True
        )

        layout.addWidget(
            username_label
        )

        layout.addWidget(
            self.username_input
        )

        password_label = QLabel(
            "Contraseña"
        )

        password_label.setObjectName(
            "fieldLabel"
        )

        self.password_input = QLineEdit()

        self.password_input.setText(
            "12345"
        )

        self.password_input.setObjectName(
            "setupField"
        )

        self.password_input.setEchoMode(
            QLineEdit.Password
        )

        layout.addWidget(
            password_label
        )

        layout.addWidget(
            self.password_input
        )

        confirm_label = QLabel(
            "Confirmar contraseña"
        )

        confirm_label.setObjectName(
            "fieldLabel"
        )

        self.confirm_password_input = QLineEdit()

        self.confirm_password_input.setText(
            "12345"
        )

        self.confirm_password_input.setObjectName(
            "setupField"
        )

        self.confirm_password_input.setEchoMode(
            QLineEdit.Password
        )

        layout.addWidget(
            confirm_label
        )

        layout.addWidget(
            self.confirm_password_input
        )

        password_row = QHBoxLayout()

        password_row.setSpacing(8)

        self.show_password_button = QPushButton(
            "Mostrar"
        )

        self.show_password_button.setObjectName(
            "showPasswordButton"
        )

        self.show_password_button.setCursor(
            Qt.PointingHandCursor
        )

        self.show_password_button.clicked.connect(
            self.toggle_password_visibility
        )

        password_row.addStretch()

        password_row.addWidget(
            self.show_password_button
        )

        layout.addLayout(
            password_row
        )

        self.admin_error = QLabel("")

        self.admin_error.setObjectName(
            "setupError"
        )

        self.admin_error.setWordWrap(
            True
        )

        layout.addWidget(
            self.admin_error
        )

        layout.addStretch()

        return page

    # ================================================================
    # MONEDA
    # ================================================================

    def currency_changed(self):
        currency = (
            self.currency_combo.currentData()
        )

        if currency == "USD":
            self.usd_yes.setChecked(
                False
            )

            self.usd_no.setChecked(
                True
            )

            self.usd_yes.setEnabled(
                False
            )

            self.usd_no.setEnabled(
                False
            )

            self.exchange_label.setText(
                "Tipo de cambio adicional"
            )

            self.exchange_input.clear()

            self.exchange_input.setEnabled(
                False
            )

            self.reference_text.setText(
                "No aplica porque USD es la moneda principal."
            )

        else:
            self.usd_yes.setEnabled(
                True
            )

            self.usd_no.setEnabled(
                True
            )

            self.exchange_label.setText(
                "Tipo de cambio del negocio"
            )

            self.reference_text.setText(
                "Se consultará al iniciar el día."
            )

            self.toggle_exchange_rate()

    def toggle_exchange_rate(self):
        if not self.usd_yes.isEnabled():
            self.exchange_input.setEnabled(
                False
            )
            return

        enabled = (
            self.usd_yes.isChecked()
        )

        self.exchange_input.setEnabled(
            enabled
        )

        if not enabled:
            self.exchange_input.clear()

    # ================================================================
    # PROGRESO
    # ================================================================

    def update_progress(self):
        self.progress_wave.set_step(
            self.current_step
        )

    # ================================================================
    # NAVEGACIÓN
    # ================================================================

    def update_navigation(self):
        self.pages.setCurrentIndex(
            self.current_step
        )

        self.update_progress()

        if self.current_step == 0:
            self.cancel_button.show()
            self.back_button.hide()
            self.next_button.setText(
                "Siguiente"
            )

        elif self.current_step < 3:
            self.cancel_button.hide()
            self.back_button.show()
            self.next_button.setText(
                "Siguiente"
            )

        else:
            self.cancel_button.hide()
            self.back_button.show()
            self.next_button.setText(
                "Finalizar"
            )

    def next_step(self):
        if not self.validate_current_step():
            return

        if self.current_step < 3:
            self.current_step += 1
            self.update_navigation()

        else:
            self.save_configuration()

    def previous_step(self):
        if self.current_step > 0:
            self.current_step -= 1
            self.update_navigation()

    # ================================================================
    # VALIDACIÓN
    # ================================================================

    def validate_current_step(self):
        if self.current_step == 0:
            return self.validate_business()

        if self.current_step == 1:
            return self.validate_currency()

        if self.current_step == 2:
            return self.validate_payment()

        if self.current_step == 3:
            return self.validate_admin()

        return True

    def validate_business(self):
        business_name = (
            self.business_input.text().strip()
        )

        if not business_name:
            self.business_error.setText(
                "Escribe el nombre del negocio."
            )

            self.business_input.setFocus()

            return False

        self.business_error.clear()

        return True

    def validate_currency(self):
        currency = (
            self.currency_combo.currentData()
        )

        if (
            currency != "USD"
            and self.usd_yes.isChecked()
        ):
            value = (
                self.exchange_input.text().strip()
            )

            if not value:
                self.currency_error.setText(
                    "Escribe el tipo de cambio del negocio."
                )

                self.exchange_input.setFocus()

                return False

            try:
                exchange_rate = float(
                    value.replace(",", ".")
                )

                if exchange_rate <= 0:
                    raise ValueError

            except ValueError:
                self.currency_error.setText(
                    "Escribe un tipo de cambio válido."
                )

                self.exchange_input.selectAll()

                self.exchange_input.setFocus()

                return False

        self.currency_error.clear()

        return True

    def validate_payment(self):
        if not (
            self.cash_check.isChecked()
            or self.card_check.isChecked()
            or self.transfer_check.isChecked()
        ):
            self.payment_error.setText(
                "Selecciona al menos un método de pago."
            )

            return False

        self.payment_error.clear()

        return True

    def validate_admin(self):
        username = (
            self.username_input.text().strip()
        )

        password = (
            self.password_input.text()
        )

        confirm_password = (
            self.confirm_password_input.text()
        )

        if not username:
            self.admin_error.setText(
                "Escribe un usuario administrador."
            )

            self.username_input.setFocus()

            return False

        if not password:
            self.admin_error.setText(
                "Escribe una contraseña."
            )

            self.password_input.setFocus()

            return False

        if len(password) < 5:
            self.admin_error.setText(
                "La contraseña debe tener al menos 5 caracteres."
            )

            self.password_input.selectAll()

            self.password_input.setFocus()

            return False

        if password != confirm_password:
            self.admin_error.setText(
                "Las contraseñas no coinciden."
            )

            self.confirm_password_input.selectAll()

            self.confirm_password_input.setFocus()

            return False

        self.admin_error.clear()

        return True

    # ================================================================
    # GUARDAR CONFIGURACIÓN
    # ================================================================

    def save_configuration(self):
        business_name = (
            self.business_input.text().strip()
        )

        phone = (
            self.phone_input.text().strip()
        )

        whatsapp = (
            self.whatsapp_input.text().strip()
        )

        address = (
            self.address_input.text().strip()
        )

        city_state = (
            self.city_state_input.text().strip()
        )

        username = (
            self.username_input.text().strip()
        )

        password = (
            self.password_input.text()
        )

        currency = (
            self.currency_combo.currentData()
        )

        usd_enabled = (
            currency != "USD"
            and self.usd_yes.isChecked()
        )

        exchange_rate = ""

        if usd_enabled:
            exchange_rate = (
                self.exchange_input.text()
                .strip()
                .replace(",", ".")
            )

        connection = get_connection()

        try:
            existing_user = connection.execute(
                """
                SELECT id, username, role
                FROM users
                WHERE username = ?
                """,
                (username,),
            ).fetchone()

            if existing_user is not None:
                user_id, _, existing_role = (
                    existing_user
                )

                if existing_role != "ADMIN":
                    self.admin_error.setText(
                        "Ese usuario ya existe. Elige otro."
                    )

                    self.username_input.setFocus()

                    return

                password_hash = hash_password(
                    password
                )

                connection.execute(
                    """
                    UPDATE users
                    SET
                        password_hash = ?,
                        role = 'ADMIN',
                        active = 1,
                        must_change_password = 0,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    """,
                    (
                        password_hash,
                        user_id,
                    ),
                )

            else:
                password_hash = hash_password(
                    password
                )

                connection.execute(
                    """
                    INSERT INTO users (
                        username,
                        password_hash,
                        role,
                        active,
                        must_change_password
                    )
                    VALUES (?, ?, 'ADMIN', 1, 0)
                    """,
                    (
                        username,
                        password_hash,
                    ),
                )

            settings = {
                "business_name": business_name,
                "business_phone": phone,
                "business_whatsapp": whatsapp,
                "business_address": address,
                "business_city_state": city_state,
                "currency_main": currency,
                "usd_enabled": (
                    "1"
                    if usd_enabled
                    else "0"
                ),
                "usd_exchange_rate": exchange_rate,
                "payment_cash_enabled": (
                    "1"
                    if self.cash_check.isChecked()
                    else "0"
                ),
                "payment_card_enabled": (
                    "1"
                    if self.card_check.isChecked()
                    else "0"
                ),
                "payment_transfer_enabled": (
                    "1"
                    if self.transfer_check.isChecked()
                    else "0"
                ),
                "initial_setup_completed": "1",
            }

            for key, value in settings.items():
                connection.execute(
                    """
                    INSERT INTO app_settings (
                        key,
                        value
                    )
                    VALUES (?, ?)
                    ON CONFLICT(key)
                    DO UPDATE SET
                        value = excluded.value
                    """,
                    (
                        key,
                        value,
                    ),
                )

            connection.commit()

            self.setup_completed = True

            self.accept()

        except Exception as error:
            connection.rollback()

            self.admin_error.setText(
                f"No se pudo guardar la configuración: {error}"
            )

        finally:
            connection.close()

    # ================================================================
    # CONTRASEÑA
    # ================================================================

    def toggle_password_visibility(self):
        if (
            self.password_input.echoMode()
            == QLineEdit.Password
        ):
            self.password_input.setEchoMode(
                QLineEdit.Normal
            )

            self.confirm_password_input.setEchoMode(
                QLineEdit.Normal
            )

            self.show_password_button.setText(
                "Ocultar"
            )

        else:
            self.password_input.setEchoMode(
                QLineEdit.Password
            )

            self.confirm_password_input.setEchoMode(
                QLineEdit.Password
            )

            self.show_password_button.setText(
                "Mostrar"
            )

    # ================================================================
    # CANCELAR
    # ================================================================

    def cancel_setup(self):
        from PySide6.QtWidgets import QMessageBox

        result = GlassMessageBox.question(
            self,
            "Cancelar configuración",
            "¿Seguro que quieres cancelar la configuración inicial?",
            QMessageBox.Yes
            | QMessageBox.No,
            QMessageBox.No,
        )

        if result == QMessageBox.Yes:
            self.reject()