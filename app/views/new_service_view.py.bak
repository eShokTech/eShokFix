from PySide6.QtCore import Qt, QPoint, Signal
from PySide6.QtGui import QPainter, QPen, QBrush, QColor
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QTextEdit,
    QComboBox,
    QDoubleSpinBox,
    QCheckBox,
    QFrame,
    QMessageBox,
    QSizePolicy,
)


class PatternWidget(QWidget):
    patternChanged = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setMinimumSize(270, 270)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        self.points = []
        self.selected = []
        self.current_pos = None
        self.drawing = False

    def _positions(self):
        w = self.width()
        h = self.height()

        size = min(w, h)
        left = (w - size) / 2
        top = (h - size) / 2

        margin = size * 0.20
        gap = (size - (margin * 2)) / 2

        return [
            QPoint(int(left + margin), int(top + margin)),
            QPoint(int(left + margin + gap), int(top + margin)),
            QPoint(int(left + margin + gap * 2), int(top + margin)),

            QPoint(int(left + margin), int(top + margin + gap)),
            QPoint(int(left + margin + gap), int(top + margin + gap)),
            QPoint(int(left + margin + gap * 2), int(top + margin + gap)),

            QPoint(int(left + margin), int(top + margin + gap * 2)),
            QPoint(int(left + margin + gap), int(top + margin + gap * 2)),
            QPoint(int(left + margin + gap * 2), int(top + margin + gap * 2)),
        ]

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        positions = self._positions()

        if len(self.selected) > 1:
            pen = QPen(QColor("#6C4AB6"), 6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            painter.setPen(pen)

            for i in range(len(self.selected) - 1):
                painter.drawLine(
                    positions[self.selected[i]],
                    positions[self.selected[i + 1]],
                )

        if self.drawing and self.current_pos and self.selected:
            pen = QPen(QColor("#6C4AB6"), 6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawLine(
                positions[self.selected[-1]],
                self.current_pos,
            )

        for index, point in enumerate(positions):
            if index in self.selected:
                painter.setPen(QPen(QColor("#6C4AB6"), 3))
                painter.setBrush(QBrush(QColor("#6C4AB6")))
                painter.drawEllipse(point, 15, 15)

                painter.setBrush(QBrush(Qt.GlobalColor.white))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(point, 5, 5)
            else:
                painter.setPen(QPen(QColor("#CBB9E8"), 3))
                painter.setBrush(QBrush(Qt.GlobalColor.white))
                painter.drawEllipse(point, 13, 13)

    def _point_at(self, pos):
        positions = self._positions()

        for index, point in enumerate(positions):
            dx = pos.x() - point.x()
            dy = pos.y() - point.y()

            if (dx * dx + dy * dy) <= 28 * 28:
                return index

        return None

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return

        index = self._point_at(event.position().toPoint())

        if index is not None:
            self.drawing = True
            self.current_pos = event.position().toPoint()

            if index not in self.selected:
                self.selected.append(index)
                self.patternChanged.emit(self.get_pattern())

            self.update()

    def mouseMoveEvent(self, event):
        if not self.drawing:
            return

        pos = event.position().toPoint()
        self.current_pos = pos

        index = self._point_at(pos)

        if index is not None and index not in self.selected:
            self.selected.append(index)
            self.patternChanged.emit(self.get_pattern())

        self.update()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drawing = False
            self.current_pos = None
            self.update()

    def clear(self):
        self.selected.clear()
        self.current_pos = None
        self.drawing = False
        self.patternChanged.emit("")
        self.update()

    def get_pattern(self):
        return "-".join(str(i + 1) for i in self.selected)


class NewServiceView(QWidget):
    finished = Signal()
    cancelled = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.parent_window = parent
        self.current_page = 0

        self.setObjectName("NewServiceView")

        self.setStyleSheet("""
            QWidget#NewServiceView {
                background: #F8F7FB;
            }

            QLabel {
                color: #182033;
            }

            QLabel#Title {
                font-size: 29px;
                font-weight: 700;
                color: #172033;
            }

            QLabel#Subtitle {
                font-size: 12px;
                color: #756A85;
            }

            QLabel#SectionTitle {
                font-size: 15px;
                font-weight: 700;
                color: #182033;
            }

            QLabel#Optional {
                font-size: 11px;
                color: #8A739F;
            }

            QLabel#Hint {
                font-size: 11px;
                color: #806A91;
            }

            QFrame#Card {
                background: white;
                border: 1px solid #E5DDF0;
                border-radius: 14px;
            }

            QLineEdit,
            QTextEdit,
            QComboBox,
            QDoubleSpinBox {
                background: white;
                border: 1px solid #DCCFEA;
                border-radius: 9px;
                padding: 8px 12px;
                color: #202437;
                font-size: 12px;
                min-height: 38px;
            }

            QLineEdit:focus,
            QTextEdit:focus,
            QComboBox:focus,
            QDoubleSpinBox:focus {
                border: 1px solid #8A62C7;
            }

            QTextEdit {
                padding-top: 10px;
            }

            QComboBox::drop-down {
                width: 30px;
                border: none;
            }

            QDoubleSpinBox {
                padding-right: 12px;
            }

            QPushButton {
                border-radius: 9px;
                padding: 9px 18px;
                font-size: 12px;
            }

            QPushButton#Primary {
                background: #6C4AB6;
                color: white;
                font-weight: 600;
                border: none;
            }

            QPushButton#Primary:hover {
                background: #5F40A5;
            }

            QPushButton#Secondary {
                background: white;
                color: #6846AD;
                border: 1px solid #D8C9ED;
            }

            QPushButton#Secondary:hover {
                background: #F8F3FD;
            }

            QPushButton#Link {
                background: transparent;
                color: #6C4AB6;
                border: 1px solid #D8C9ED;
            }

            QPushButton#Link:hover {
                background: #F7F1FD;
            }

            QCheckBox {
                color: #51455D;
                font-size: 12px;
                spacing: 8px;
            }

            QCheckBox::indicator {
                width: 16px;
                height: 16px;
            }
        """)

        self.build_ui()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(60, 34, 60, 26)
        root.setSpacing(18)

        # ---------------------------------------------------------
        # HEADER
        # ---------------------------------------------------------

        header = QHBoxLayout()
        header.setSpacing(12)

        title_box = QVBoxLayout()
        title_box.setSpacing(3)

        title = QLabel("Nuevo expediente")
        title.setObjectName("Title")

        subtitle = QLabel(
            "Registra lo necesario. Los datos opcionales aparecen cuando los necesitas."
        )
        subtitle.setObjectName("Subtitle")

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        header.addLayout(title_box)
        header.addStretch()

        self.back_services_button = QPushButton("← Servicios")
        self.back_services_button.setObjectName("Secondary")
        self.back_services_button.clicked.connect(self.cancel)

        header.addWidget(self.back_services_button)

        root.addLayout(header)

        # ---------------------------------------------------------
        # PAGE CONTAINER
        # ---------------------------------------------------------

        self.page_container = QFrame()
        self.page_container.setObjectName("PageContainer")

        page_layout = QVBoxLayout(self.page_container)
        page_layout.setContentsMargins(0, 0, 0, 0)

        self.page_one = self.build_expedient_page()
        self.page_two = self.build_payment_page()

        page_layout.addWidget(self.page_one)
        page_layout.addWidget(self.page_two)

        self.page_two.hide()

        root.addWidget(self.page_container, 1)

        # ---------------------------------------------------------
        # FOOTER
        # ---------------------------------------------------------

        footer = QHBoxLayout()
        footer.setSpacing(10)

        self.footer_hint = QLabel(
            "Los campos opcionales pueden dejarse vacíos."
        )
        self.footer_hint.setObjectName("Hint")

        footer.addWidget(self.footer_hint)
        footer.addStretch()

        self.previous_button = QPushButton("← Anterior")
        self.previous_button.setObjectName("Secondary")
        self.previous_button.clicked.connect(self.previous_page)
        self.previous_button.hide()

        self.next_button = QPushButton("Siguiente →")
        self.next_button.setObjectName("Primary")
        self.next_button.setMinimumWidth(175)
        self.next_button.clicked.connect(self.next_page)

        self.create_button = QPushButton("Crear expediente")
        self.create_button.setObjectName("Primary")
        self.create_button.setMinimumWidth(190)
        self.create_button.clicked.connect(self.create_service)
        self.create_button.hide()

        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.setObjectName("Secondary")
        self.cancel_button.clicked.connect(self.cancel)

        footer.addWidget(self.cancel_button)
        footer.addStretch()
        footer.addWidget(self.previous_button)
        footer.addWidget(self.next_button)
        footer.addWidget(self.create_button)

        root.addLayout(footer)

    # =============================================================
    # PAGE 1
    # =============================================================

    def build_expedient_page(self):
        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        # ---------------------------------------------------------
        # CLIENT + EQUIPMENT
        # ---------------------------------------------------------

        top = QHBoxLayout()
        top.setSpacing(14)

        # CLIENT
        client_card = self.card()

        client_layout = QVBoxLayout(client_card)
        client_layout.setContentsMargins(18, 16, 18, 16)
        client_layout.setSpacing(10)

        client_header = QHBoxLayout()

        label = QLabel("Cliente")
        label.setObjectName("SectionTitle")

        optional = QLabel("Opcional")
        optional.setObjectName("Optional")

        client_header.addWidget(label)
        client_header.addStretch()
        client_header.addWidget(optional)

        client_layout.addLayout(client_header)

        self.client_name = QLineEdit()
        self.client_name.setPlaceholderText("Nombre del cliente")
        self.client_name.hide()

        self.client_phone = QLineEdit()
        self.client_phone.setPlaceholderText("Teléfono")
        self.client_phone.hide()

        self.client_button = QPushButton("+ Registrar cliente")
        self.client_button.setObjectName("Link")
        self.client_button.clicked.connect(self.toggle_client)

        client_layout.addWidget(self.client_name)
        client_layout.addWidget(self.client_phone)
        client_layout.addWidget(self.client_button)

        top.addWidget(client_card, 1)

        # EQUIPMENT
        equipment_card = self.card()

        equipment_layout = QVBoxLayout(equipment_card)
        equipment_layout.setContentsMargins(18, 16, 18, 16)
        equipment_layout.setSpacing(10)

        equipment_header = QHBoxLayout()

        equipment_title = QLabel("Equipo")
        equipment_title.setObjectName("SectionTitle")

        equipment_hint = QLabel("Marca y modelo")
        equipment_hint.setObjectName("Optional")

        equipment_header.addWidget(equipment_title)
        equipment_header.addStretch()
        equipment_header.addWidget(equipment_hint)

        equipment_layout.addLayout(equipment_header)

        equipment_fields = QHBoxLayout()
        equipment_fields.setSpacing(8)

        self.brand_input = QLineEdit()
        self.brand_input.setPlaceholderText("Marca")

        self.model_input = QLineEdit()
        self.model_input.setPlaceholderText("Modelo")

        equipment_fields.addWidget(self.brand_input)
        equipment_fields.addWidget(self.model_input)

        equipment_layout.addLayout(equipment_fields)

        self.extra_equipment_widget = QWidget()
        extra_layout = QGridLayout(self.extra_equipment_widget)
        extra_layout.setContentsMargins(0, 0, 0, 0)
        extra_layout.setHorizontalSpacing(8)
        extra_layout.setVerticalSpacing(8)

        self.imei_input = QLineEdit()
        self.imei_input.setPlaceholderText("IMEI")

        self.imei2_input = QLineEdit()
        self.imei2_input.setPlaceholderText("IMEI 2")

        self.serial_input = QLineEdit()
        self.serial_input.setPlaceholderText("Número de serie")

        self.color_input = QLineEdit()
        self.color_input.setPlaceholderText("Color")

        extra_layout.addWidget(self.imei_input, 0, 0)
        extra_layout.addWidget(self.imei2_input, 0, 1)
        extra_layout.addWidget(self.serial_input, 1, 0)
        extra_layout.addWidget(self.color_input, 1, 1)

        self.extra_equipment_widget.hide()

        equipment_layout.addWidget(self.extra_equipment_widget)

        self.more_equipment_button = QPushButton("+ Más datos del equipo")
        self.more_equipment_button.setObjectName("Link")
        self.more_equipment_button.clicked.connect(self.toggle_equipment)

        equipment_layout.addWidget(self.more_equipment_button)

        top.addWidget(equipment_card, 1)

        layout.addLayout(top)

        # ---------------------------------------------------------
        # SERVICE
        # ---------------------------------------------------------

        service_card = self.card()

        service_layout = QVBoxLayout(service_card)
        service_layout.setContentsMargins(18, 16, 18, 16)
        service_layout.setSpacing(8)

        service_header = QHBoxLayout()

        service_title = QLabel("Servicio solicitado")
        service_title.setObjectName("SectionTitle")

        service_hint = QLabel("¿Qué necesita el cliente?")
        service_hint.setObjectName("Optional")

        service_header.addWidget(service_title)
        service_header.addStretch()
        service_header.addWidget(service_hint)

        service_layout.addLayout(service_header)

        self.service_combo = QComboBox()
        self.service_combo.addItems([
            "Cambio de pantalla",
            "Cambio de batería",
            "Cambio de centro de carga",
            "Diagnóstico",
            "Liberación / IMEI",
            "Otro",
        ])

        service_layout.addWidget(self.service_combo)

        self.failure_input = QTextEdit()
        self.failure_input.setPlaceholderText(
            "Describe brevemente la falla o solicitud..."
        )
        self.failure_input.setFixedHeight(76)

        service_layout.addWidget(self.failure_input)

        layout.addWidget(service_card)

        # ---------------------------------------------------------
        # SECURITY + DAMAGE + OBJECTS
        # ---------------------------------------------------------

        bottom = QHBoxLayout()
        bottom.setSpacing(14)

        # SECURITY
        security_card = self.card()

        security_layout = QVBoxLayout(security_card)
        security_layout.setContentsMargins(18, 16, 18, 14)
        security_layout.setSpacing(8)

        security_header = QHBoxLayout()

        security_title = QLabel("Seguridad")
        security_title.setObjectName("SectionTitle")

        security_optional = QLabel("Opcional")
        security_optional.setObjectName("Optional")

        security_header.addWidget(security_title)
        security_header.addStretch()
        security_header.addWidget(security_optional)

        security_layout.addLayout(security_header)

        self.security_combo = QComboBox()
        self.security_combo.addItems([
            "No",
            "PIN",
            "Contraseña",
            "Patrón",
        ])

        self.security_combo.currentTextChanged.connect(
            self.security_changed
        )

        security_layout.addWidget(self.security_combo)

        self.security_input = QLineEdit()
        self.security_input.setPlaceholderText("Escribe el PIN o contraseña")
        self.security_input.hide()

        security_layout.addWidget(self.security_input)

        self.pattern_container = QWidget()
        pattern_layout = QVBoxLayout(self.pattern_container)
        pattern_layout.setContentsMargins(0, 0, 0, 0)
        pattern_layout.setSpacing(2)

        pattern_hint = QLabel(
            "Dibuja el patrón sobre los 9 puntos"
        )
        pattern_hint.setObjectName("Hint")
        pattern_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)

        pattern_layout.addWidget(pattern_hint)

        self.pattern_widget = PatternWidget()
        self.pattern_widget.setFixedHeight(215)

        pattern_layout.addWidget(
            self.pattern_widget,
            1,
        )

        clear_pattern = QPushButton("Limpiar patrón")
        clear_pattern.setObjectName("Link")
        clear_pattern.clicked.connect(self.pattern_widget.clear)

        pattern_layout.addWidget(
            clear_pattern,
            alignment=Qt.AlignmentFlag.AlignRight,
        )

        self.pattern_container.hide()

        security_layout.addWidget(
            self.pattern_container,
            1,
        )

        bottom.addWidget(security_card, 1)

        # DAMAGE
        damage_card = self.card()

        damage_layout = QVBoxLayout(damage_card)
        damage_layout.setContentsMargins(18, 16, 18, 14)
        damage_layout.setSpacing(8)

        damage_header = QHBoxLayout()

        damage_title = QLabel("Daños visibles")
        damage_title.setObjectName("SectionTitle")

        damage_optional = QLabel("Opcional")
        damage_optional.setObjectName("Optional")

        damage_header.addWidget(damage_title)
        damage_header.addStretch()
        damage_header.addWidget(damage_optional)

        damage_layout.addLayout(damage_header)

        self.damage_input = QTextEdit()
        self.damage_input.setPlaceholderText(
            "Ej. Pantalla estrellada, golpes, rayones..."
        )
        self.damage_input.setFixedHeight(120)

        damage_layout.addWidget(self.damage_input)

        bottom.addWidget(damage_card, 1)

        # OBJECTS
        objects_card = self.card()

        objects_layout = QVBoxLayout(objects_card)
        objects_layout.setContentsMargins(18, 16, 18, 14)
        objects_layout.setSpacing(8)

        objects_header = QHBoxLayout()

        objects_title = QLabel("Objetos entregados")
        objects_title.setObjectName("SectionTitle")

        objects_optional = QLabel("Opcional")
        objects_optional.setObjectName("Optional")

        objects_header.addWidget(objects_title)
        objects_header.addStretch()
        objects_header.addWidget(objects_optional)

        objects_layout.addLayout(objects_header)

        self.objects_input = QTextEdit()
        self.objects_input.setPlaceholderText(
            "Ej. Funda, cargador, SIM, cable..."
        )
        self.objects_input.setFixedHeight(120)

        objects_layout.addWidget(self.objects_input)

        bottom.addWidget(objects_card, 1)

        layout.addLayout(bottom)

        return page

    # =============================================================
    # PAGE 2 - COBRO
    # =============================================================

    def build_payment_page(self):
        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        title_row = QHBoxLayout()

        title_box = QVBoxLayout()
        title_box.setSpacing(3)

        title = QLabel("Cobro")
        title.setObjectName("SectionTitle")
        title.setStyleSheet("""
            font-size: 26px;
            font-weight: 700;
        """)

        subtitle = QLabel(
            "Define el precio y el anticipo antes de crear el expediente."
        )
        subtitle.setObjectName("Subtitle")

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        title_row.addLayout(title_box)
        title_row.addStretch()

        layout.addLayout(title_row)

        # MAIN PAYMENT CARD
        payment_card = self.card()

        payment_layout = QVBoxLayout(payment_card)
        payment_layout.setContentsMargins(30, 28, 30, 28)
        payment_layout.setSpacing(22)

        fields = QGridLayout()
        fields.setHorizontalSpacing(18)
        fields.setVerticalSpacing(12)

        cotizacion_label = QLabel("Cotización")
        cotizacion_label.setObjectName("SectionTitle")

        anticipo_label = QLabel("Anticipo")
        anticipo_label.setObjectName("SectionTitle")

        pago_label = QLabel("Forma de pago")
        pago_label.setObjectName("SectionTitle")

        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 9999999.99)
        self.price_input.setDecimals(2)
        self.price_input.setPrefix("$ ")
        self.price_input.setButtonSymbols(
            QDoubleSpinBox.ButtonSymbols.NoButtons
        )
        self.price_input.setMinimumHeight(48)
        self.price_input.valueChanged.connect(self.update_balance)

        self.advance_input = QDoubleSpinBox()
        self.advance_input.setRange(0, 9999999.99)
        self.advance_input.setDecimals(2)
        self.advance_input.setPrefix("$ ")
        self.advance_input.setButtonSymbols(
            QDoubleSpinBox.ButtonSymbols.NoButtons
        )
        self.advance_input.setMinimumHeight(48)
        self.advance_input.valueChanged.connect(self.update_balance)

        self.payment_combo = QComboBox()
        self.payment_combo.addItems([
            "Efectivo",
            "Tarjeta",
            "Transferencia",
        ])
        self.payment_combo.setMinimumHeight(48)

        fields.addWidget(cotizacion_label, 0, 0)
        fields.addWidget(self.price_input, 0, 1)

        fields.addWidget(anticipo_label, 1, 0)
        fields.addWidget(self.advance_input, 1, 1)

        fields.addWidget(pago_label, 2, 0)
        fields.addWidget(self.payment_combo, 2, 1)

        fields.setColumnStretch(0, 1)
        fields.setColumnStretch(1, 4)

        payment_layout.addLayout(fields)

        # BALANCE
        balance_frame = QFrame()
        balance_frame.setStyleSheet("""
            QFrame {
                background: #F3ECFA;
                border: 1px solid #E1D3F1;
                border-radius: 12px;
            }
        """)

        balance_layout = QHBoxLayout(balance_frame)
        balance_layout.setContentsMargins(18, 14, 18, 14)

        balance_text = QLabel("Saldo restante")
        balance_text.setStyleSheet("""
            font-size: 13px;
            color: #675579;
            font-weight: 600;
        """)

        self.balance_label = QLabel("$ 0.00")
        self.balance_label.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )
        self.balance_label.setStyleSheet("""
            font-size: 22px;
            color: #6C4AB6;
            font-weight: 700;
        """)

        balance_layout.addWidget(balance_text)
        balance_layout.addStretch()
        balance_layout.addWidget(self.balance_label)

        payment_layout.addWidget(balance_frame)

        # QR
        self.qr_check = QCheckBox(
            "Incluir QR del expediente en la hoja de servicio"
        )

        payment_layout.addWidget(self.qr_check)

        layout.addWidget(payment_card)

        layout.addStretch(1)

        return page

    # =============================================================
    # HELPERS
    # =============================================================

    def card(self):
        frame = QFrame()
        frame.setObjectName("Card")
        frame.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Preferred,
        )
        return frame

    def toggle_client(self):
        visible = self.client_name.isVisible()

        self.client_name.setVisible(not visible)
        self.client_phone.setVisible(not visible)

        if visible:
            self.client_button.setText("+ Registrar cliente")
        else:
            self.client_button.setText("− Ocultar datos del cliente")

    def toggle_equipment(self):
        visible = self.extra_equipment_widget.isVisible()

        self.extra_equipment_widget.setVisible(not visible)

        if visible:
            self.more_equipment_button.setText(
                "+ Más datos del equipo"
            )
        else:
            self.more_equipment_button.setText(
                "− Ocultar datos del equipo"
            )

    def security_changed(self, value):
        self.security_input.hide()
        self.pattern_container.hide()

        if value in ("PIN", "Contraseña"):
            self.security_input.setPlaceholderText(
                "Escribe el PIN" if value == "PIN"
                else "Escribe la contraseña"
            )
            self.security_input.show()

        elif value == "Patrón":
            self.pattern_container.show()

    def update_balance(self):
        price = self.price_input.value()
        advance = self.advance_input.value()

        balance = max(price - advance, 0)

        self.balance_label.setText(
            f"$ {balance:,.2f}"
        )

    # =============================================================
    # NAVIGATION
    # =============================================================

    def next_page(self):
        if not self.validate_first_page():
            return

        self.current_page = 1

        self.page_one.hide()
        self.page_two.show()

        self.next_button.hide()
        self.previous_button.show()
        self.create_button.show()

        self.footer_hint.setText(
            "Revisa el cobro antes de crear el expediente."
        )

    def previous_page(self):
        self.current_page = 0

        self.page_two.hide()
        self.page_one.show()

        self.previous_button.hide()
        self.create_button.hide()
        self.next_button.show()

        self.footer_hint.setText(
            "Los campos opcionales pueden dejarse vacíos."
        )

    # =============================================================
    # VALIDATION
    # =============================================================

    def validate_first_page(self):
        if not self.brand_input.text().strip():
            QMessageBox.warning(
                self,
                "Equipo",
                "Indica la marca del equipo.",
            )
            self.brand_input.setFocus()
            return False

        if not self.model_input.text().strip():
            QMessageBox.warning(
                self,
                "Equipo",
                "Indica el modelo del equipo.",
            )
            self.model_input.setFocus()
            return False

        if not self.failure_input.toPlainText().strip():
            QMessageBox.warning(
                self,
                "Servicio solicitado",
                "Describe brevemente la falla o solicitud.",
            )
            self.failure_input.setFocus()
            return False

        security = self.security_combo.currentText()

        if security in ("PIN", "Contraseña"):
            if not self.security_input.text().strip():
                QMessageBox.warning(
                    self,
                    "Seguridad",
                    f"Escribe el {security.lower()} del equipo.",
                )
                self.security_input.setFocus()
                return False

        if security == "Patrón":
            if len(self.pattern_widget.selected) < 4:
                QMessageBox.warning(
                    self,
                    "Patrón",
                    "Dibuja un patrón utilizando al menos 4 puntos.",
                )
                return False

        return True

    def validate_payment(self):
        price = self.price_input.value()
        advance = self.advance_input.value()

        if price <= 0:
            QMessageBox.warning(
                self,
                "Cobro",
                "Indica la cotización del servicio.",
            )
            self.price_input.setFocus()
            return False

        if advance > price:
            QMessageBox.warning(
                self,
                "Cobro",
                "El anticipo no puede ser mayor que la cotización.",
            )
            self.advance_input.setFocus()
            return False

        return True

    # =============================================================
    # CREATE
    # =============================================================

    def create_service(self):
        if not self.validate_payment():
            return

        try:
            from app.models.client import Client
            from app.models.device import Device
            from app.models.service_order import ServiceOrder

            from app.services.client_service import create_client
            from app.services.device_service import create_device
            from app.services.service_order_service import create_service_order

            client_id = None

            client_name = self.client_name.text().strip()

            if client_name:
                client = Client(
                    name=client_name,
                    phone=self.client_phone.text().strip(),
                )

                client_id = create_client(client)

            device_notes = []

            if self.imei_input.text().strip():
                device_notes.append(
                    f"IMEI: {self.imei_input.text().strip()}"
                )

            if self.imei2_input.text().strip():
                device_notes.append(
                    f"IMEI 2: {self.imei2_input.text().strip()}"
                )

            if self.serial_input.text().strip():
                device_notes.append(
                    f"Serie: {self.serial_input.text().strip()}"
                )

            if self.color_input.text().strip():
                device_notes.append(
                    f"Color: {self.color_input.text().strip()}"
                )

            device = Device(
                client_id=client_id,
                brand=self.brand_input.text().strip(),
                model=self.model_input.text().strip(),
                notes="\n".join(device_notes),
            )

            device_id = create_device(device)

            security = self.security_combo.currentText()

            if security == "No":
                security_value = ""
            elif security == "Patrón":
                security_value = self.pattern_widget.get_pattern()
            else:
                security_value = self.security_input.text().strip()

            service_type = self.service_combo.currentText()
            failure = self.failure_input.toPlainText().strip()

            full_failure = f"{service_type}: {failure}"

            notes = []

            damage = self.damage_input.toPlainText().strip()
            objects = self.objects_input.toPlainText().strip()

            if damage:
                notes.append(
                    f"Daños visibles: {damage}"
                )

            if objects:
                notes.append(
                    f"Objetos entregados: {objects}"
                )

            if security_value:
                notes.append(
                    f"Seguridad: {security}"
                )

            order = ServiceOrder(
                client_id=client_id,
                device_id=device_id,
                customer_name=client_name,
                customer_phone=self.client_phone.text().strip(),
                failure_description=full_failure,
                diagnosis="",
                technician="",
                status="Recibido",
                price=self.price_input.value(),
                advance=self.advance_input.value(),
                balance=max(
                    self.price_input.value()
                    - self.advance_input.value(),
                    0,
                ),
                payment_method=self.payment_combo.currentText(),
                notes="\n".join(notes),
                include_qr=self.qr_check.isChecked(),
            )

            created = create_service_order(order)

            if created:
                QMessageBox.information(
                    self,
                    "Expediente creado",
                    f"El expediente {created.folio} se creó correctamente.",
                )

                self.finished.emit()

        except Exception as e:
            QMessageBox.critical(
                self,
                "Error",
                f"No fue posible crear el expediente.\n\n{e}",
            )

    def cancel(self):
        self.cancelled.emit()