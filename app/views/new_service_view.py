from PySide6.QtCore import Qt, QPoint, Signal
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QComboBox, QDoubleSpinBox, QCheckBox, QFrame,
    QMessageBox, QSizePolicy, QScrollArea, QRadioButton, QButtonGroup,
)


class PatternWidget(QWidget):
    patternChanged = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(220, 220)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.selected = []
        self.current_pos = None
        self.drawing = False

    def _positions(self):
        w = self.width()
        h = self.height()
        size = min(w, h)
        left = (w - size) / 2
        top = (h - size) / 2
        margin = size * 0.18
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
                painter.drawLine(positions[self.selected[i]], positions[self.selected[i + 1]])

        if self.drawing and self.current_pos and self.selected:
            pen = QPen(QColor("#6C4AB6"), 6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawLine(positions[self.selected[-1]], self.current_pos)

        for index, point in enumerate(positions):
            if index in self.selected:
                painter.setPen(QPen(QColor("#6C4AB6"), 3))
                painter.setBrush(QBrush(QColor("#6C4AB6")))
                painter.drawEllipse(point, 14, 14)
                painter.setBrush(QBrush(Qt.GlobalColor.white))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(point, 5, 5)
                if index == self.selected[0]:
                    painter.setPen(QPen(QColor("#6C4AB6")))
                    font = QFont()
                    font.setBold(True)
                    font.setPointSize(8)
                    painter.setFont(font)
                    painter.drawText(point.x() - 16, point.y() - 18, 32, 14,
                                     Qt.AlignmentFlag.AlignCenter, "1")
            else:
                painter.setPen(QPen(QColor("#CBB9E8"), 2))
                painter.setBrush(QBrush(Qt.GlobalColor.white))
                painter.drawEllipse(point, 12, 12)

    def _point_at(self, pos):
        positions = self._positions()
        for index, point in enumerate(positions):
            dx = pos.x() - point.x()
            dy = pos.y() - point.y()
            if (dx * dx + dy * dy) <= 26 * 26:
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
        self.selected_client_id = None
        self.selected_device_id = None
        self.client_devices_cache = []

        self.setObjectName("NewServiceView")
        self.setStyleSheet("""
            QWidget#NewServiceView {
                background: #F8F7FB;
            }
            QLabel {
                color: #182033;
            }
            QLabel#Title {
                font-size: 26px;
                font-weight: 700;
                color: #172033;
            }
            QLabel#Subtitle {
                font-size: 12px;
                color: #756A85;
            }
            QLabel#SectionTitle {
                font-size: 14px;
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
                background: #FFFFFF;
                border: 1px solid #E5DDF0;
                border-radius: 12px;
            }
            QLineEdit, QTextEdit, QComboBox, QDoubleSpinBox {
                background: #FFFFFF;
                border: 1px solid #DCCFEA;
                border-radius: 8px;
                padding: 7px 11px;
                color: #202437;
                font-size: 12px;
                min-height: 34px;
            }
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {
                border: 1px solid #8A62C7;
            }
            QComboBox {
                background: #FFFFFF;
                color: #202437;
            }
            QComboBox QAbstractItemView {
                background: #FFFFFF;
                color: #202437;
                selection-background-color: #EDE4F7;
                selection-color: #202437;
                border: 1px solid #DCCFEA;
            }
            QComboBox::drop-down {
                width: 28px;
                border: none;
                background: transparent;
            }
            QTextEdit {
                padding-top: 8px;
            }
            QDoubleSpinBox {
                padding-right: 10px;
            }
            QPushButton {
                border-radius: 8px;
                padding: 8px 16px;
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
                background: #FFFFFF;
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
            QPushButton#SmallMore {
                background: #F3ECFA;
                color: #6C4AB6;
                border: 1px solid #D8C9ED;
                border-radius: 6px;
                padding: 3px 9px;
                font-size: 11px;
                font-weight: 600;
                min-height: 26px;
            }
            QPushButton#SmallMore:hover {
                background: #EDE4F7;
            }
            QCheckBox {
                color: #51455D;
                font-size: 12px;
                spacing: 8px;
            }
            QRadioButton {
                color: #6C4AB6;
                font-size: 13px;
                font-weight: 500;
                spacing: 8px;
            }
            QRadioButton::indicator {
                width: 16px;
                height: 16px;
                border-radius: 9px;
                border: 2px solid #C4B0E0;
                background: white;
            }
            QRadioButton::indicator:checked {
                background: #6C4AB6;
                border: 2px solid #6C4AB6;
            }
            QRadioButton::indicator:checked:hover {
                background: #5F40A5;
            }
            QScrollArea {
                border: none;
                background: transparent;
            }
        """)
        self.build_ui()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 22, 40, 18)
        root.setSpacing(14)

        # HEADER
        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel("Nuevo expediente")
        title.setObjectName("Title")
        subtitle = QLabel("Registra lo necesario. Los datos opcionales aparecen cuando los necesitas.")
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

        # PAGES
        self.page_container = QWidget()
        page_layout = QVBoxLayout(self.page_container)
        page_layout.setContentsMargins(0, 0, 0, 0)
        self.page_one = self.build_expedient_page()
        self.page_two = self.build_payment_page()
        page_layout.addWidget(self.page_one)
        page_layout.addWidget(self.page_two)
        self.page_two.hide()
        root.addWidget(self.page_container, 1)

        # FOOTER
        footer = QHBoxLayout()
        self.footer_hint = QLabel("Los campos opcionales pueden dejarse vacíos.")
        self.footer_hint.setObjectName("Hint")
        footer.addWidget(self.footer_hint)
        footer.addStretch()
        self.previous_button = QPushButton("← Anterior")
        self.previous_button.setObjectName("Secondary")
        self.previous_button.clicked.connect(self.previous_page)
        self.previous_button.hide()
        self.next_button = QPushButton("Siguiente →")
        self.next_button.setObjectName("Primary")
        self.next_button.setMinimumWidth(150)
        self.next_button.clicked.connect(self.next_page)
        self.create_button = QPushButton("Crear expediente")
        self.create_button.setObjectName("Primary")
        self.create_button.setMinimumWidth(165)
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

    def build_expedient_page(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 8, 12, 24)
        layout.setSpacing(16)

        # ---------- CLIENTE ----------
        client_card = self.card()
        client_layout = QVBoxLayout(client_card)
        client_layout.setContentsMargins(20, 16, 20, 16)
        client_layout.setSpacing(12)

        client_header = QHBoxLayout()
        label = QLabel("Cliente")
        label.setObjectName("SectionTitle")
        optional = QLabel("Opcional")
        optional.setObjectName("Optional")
        client_header.addWidget(label)
        client_header.addStretch()
        client_header.addWidget(optional)
        client_layout.addLayout(client_header)

        type_row = QHBoxLayout()
        type_row.addStretch()
        self.radio_occasional = QRadioButton("Ocasional")
        self.radio_existing = QRadioButton("Cliente existente")
        self.radio_occasional.setChecked(True)
        self.client_type_group = QButtonGroup(self)
        self.client_type_group.addButton(self.radio_occasional)
        self.client_type_group.addButton(self.radio_existing)
        self.radio_occasional.toggled.connect(self.on_client_type_changed)
        type_row.addWidget(self.radio_occasional)
        type_row.addSpacing(24)
        type_row.addWidget(self.radio_existing)
        type_row.addStretch()
        client_layout.addLayout(type_row)

        self.client_fields_container = QWidget()
        self.client_fields_layout = QVBoxLayout(self.client_fields_container)
        self.client_fields_layout.setContentsMargins(0, 4, 0, 0)
        self.client_fields_layout.setSpacing(8)

        self.occasional_widget = QWidget()
        occ_layout = QVBoxLayout(self.occasional_widget)
        occ_layout.setContentsMargins(0, 0, 0, 0)
        occ_layout.setSpacing(8)
        self.client_name = QLineEdit()
        self.client_name.setPlaceholderText("Nombre del cliente")
        self.client_phone = QLineEdit()
        self.client_phone.setPlaceholderText("Teléfono")
        occ_layout.addWidget(self.client_name)
        occ_layout.addWidget(self.client_phone)
        self.client_fields_layout.addWidget(self.occasional_widget)

        self.existing_widget = QWidget()
        exist_layout = QVBoxLayout(self.existing_widget)
        exist_layout.setContentsMargins(0, 0, 0, 0)
        exist_layout.setSpacing(8)
        self.client_search = QLineEdit()
        self.client_search.setPlaceholderText("Buscar por nombre o ID y presiona Enter...")
        self.client_search.returnPressed.connect(self.search_client)
        exist_layout.addWidget(self.client_search)
        self.client_info_label = QLabel("")
        self.client_info_label.setObjectName("Hint")
        self.client_info_label.hide()
        exist_layout.addWidget(self.client_info_label)
        self.existing_widget.hide()
        self.client_fields_layout.addWidget(self.existing_widget)

        client_layout.addWidget(self.client_fields_container)

        fingerprint_hint = QLabel("Huella dactilar (próximamente)")
        fingerprint_hint.setObjectName("Hint")
        client_layout.addWidget(fingerprint_hint)

        layout.addWidget(client_card)

        # ---------- EQUIPO ----------
        equipment_card = self.card()
        equipment_layout = QVBoxLayout(equipment_card)
        equipment_layout.setContentsMargins(18, 14, 18, 14)
        equipment_layout.setSpacing(10)

        equipment_header = QHBoxLayout()
        equipment_title = QLabel("Equipo")
        equipment_title.setObjectName("SectionTitle")
        equipment_hint = QLabel("Siempre editable")
        equipment_hint.setObjectName("Optional")
        equipment_header.addWidget(equipment_title)
        equipment_header.addStretch()
        equipment_header.addWidget(equipment_hint)
        equipment_layout.addLayout(equipment_header)

        self.prev_equipment_row = QWidget()
        prev_layout = QHBoxLayout(self.prev_equipment_row)
        prev_layout.setContentsMargins(0, 0, 0, 0)
        prev_layout.setSpacing(8)
        self.prev_equipment_combo = QComboBox()
        self.prev_equipment_combo.currentIndexChanged.connect(self.on_prev_equipment_selected)
        prev_layout.addWidget(self.prev_equipment_combo, 1)
        self.more_button = QPushButton("Más")
        self.more_button.setObjectName("SmallMore")
        self.more_button.clicked.connect(self.open_equipment_history)
        self.more_button.hide()
        prev_layout.addWidget(self.more_button)
        self.prev_equipment_row.hide()
        equipment_layout.addWidget(self.prev_equipment_row)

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

        layout.addWidget(equipment_card)

        # ---------- SERVICIO + SEGURIDAD ----------
        mid = QHBoxLayout()
        mid.setSpacing(14)

        service_card = self.card()
        service_layout = QVBoxLayout(service_card)
        service_layout.setContentsMargins(16, 14, 16, 14)
        service_layout.setSpacing(8)
        service_header = QHBoxLayout()
        service_title = QLabel("Servicio solicitado")
        service_title.setObjectName("SectionTitle")
        service_hint = QLabel("¿Qué necesita?")
        service_hint.setObjectName("Optional")
        service_header.addWidget(service_title)
        service_header.addStretch()
        service_header.addWidget(service_hint)
        service_layout.addLayout(service_header)
        self.service_combo = QComboBox()
        self.service_combo.addItems([
            "Cambio de pantalla", "Cambio de batería", "Cambio de centro de carga",
            "Diagnóstico", "Liberación / IMEI", "Otro",
        ])
        service_layout.addWidget(self.service_combo)
        self.failure_input = QTextEdit()
        self.failure_input.setPlaceholderText("Describe la falla o solicitud...")
        self.failure_input.setFixedHeight(72)
        service_layout.addWidget(self.failure_input)
        mid.addWidget(service_card, 1)

        security_card = self.card()
        security_layout = QVBoxLayout(security_card)
        security_layout.setContentsMargins(16, 14, 16, 14)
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
        self.security_combo.addItems(["No", "PIN", "Contraseña", "Patrón"])
        self.security_combo.currentTextChanged.connect(self.security_changed)
        security_layout.addWidget(self.security_combo)
        self.security_input = QLineEdit()
        self.security_input.setPlaceholderText("PIN o contraseña")
        self.security_input.hide()
        security_layout.addWidget(self.security_input)
        self.pattern_container = QWidget()
        pattern_layout = QVBoxLayout(self.pattern_container)
        pattern_layout.setContentsMargins(0, 6, 0, 0)
        pattern_layout.setSpacing(6)
        pattern_hint = QLabel("Dibuja el patrón (mín. 4 puntos)")
        pattern_hint.setObjectName("Hint")
        pattern_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        pattern_layout.addWidget(pattern_hint)
        self.pattern_widget = PatternWidget()
        self.pattern_widget.setMinimumHeight(190)
        self.pattern_widget.setMaximumHeight(220)
        pattern_layout.addWidget(self.pattern_widget, 0, Qt.AlignmentFlag.AlignHCenter)
        clear_row = QHBoxLayout()
        clear_row.addStretch()
        clear_pattern = QPushButton("Limpiar")
        clear_pattern.setObjectName("Link")
        clear_pattern.clicked.connect(self.pattern_widget.clear)
        clear_row.addWidget(clear_pattern)
        pattern_layout.addLayout(clear_row)
        self.pattern_container.hide()
        security_layout.addWidget(self.pattern_container)
        mid.addWidget(security_card, 1)
        layout.addLayout(mid)

        # ---------- DAÑOS + OBJETOS ----------
        bottom = QHBoxLayout()
        bottom.setSpacing(14)

        damage_card = self.card()
        damage_layout = QVBoxLayout(damage_card)
        damage_layout.setContentsMargins(16, 14, 16, 14)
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
        self.damage_input.setPlaceholderText("Ej. Pantalla estrellada, golpes...")
        self.damage_input.setFixedHeight(90)
        damage_layout.addWidget(self.damage_input)
        bottom.addWidget(damage_card, 1)

        objects_card = self.card()
        objects_layout = QVBoxLayout(objects_card)
        objects_layout.setContentsMargins(16, 14, 16, 14)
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
        self.objects_input.setPlaceholderText("Ej. Funda, cargador, SIM...")
        self.objects_input.setFixedHeight(90)
        objects_layout.addWidget(self.objects_input)
        bottom.addWidget(objects_card, 1)
        layout.addLayout(bottom)

        layout.addStretch()
        scroll.setWidget(content)
        return scroll

    def build_payment_page(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.setSpacing(16)

        title_row = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel("Cobro")
        title.setObjectName("SectionTitle")
        title.setStyleSheet("font-size: 22px; font-weight: 700;")
        subtitle = QLabel("Define el precio y el anticipo antes de crear el expediente.")
        subtitle.setObjectName("Subtitle")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        title_row.addLayout(title_box)
        title_row.addStretch()
        layout.addLayout(title_row)

        payment_card = self.card()
        payment_layout = QVBoxLayout(payment_card)
        payment_layout.setContentsMargins(24, 20, 24, 20)
        payment_layout.setSpacing(16)

        pago_label = QLabel("Forma de pago")
        pago_label.setObjectName("SectionTitle")
        payment_layout.addWidget(pago_label)

        self.payment_combo = QComboBox()
        self.payment_combo.addItems(["Efectivo", "Tarjeta", "Transferencia"])
        self.payment_combo.setMinimumHeight(40)
        self.payment_combo.currentTextChanged.connect(self.on_payment_method_changed)
        payment_layout.addWidget(self.payment_combo)

        self.payment_extra_container = QWidget()
        self.payment_extra_layout = QVBoxLayout(self.payment_extra_container)
        self.payment_extra_layout.setContentsMargins(0, 8, 0, 0)
        self.payment_extra_layout.setSpacing(10)
        payment_layout.addWidget(self.payment_extra_container)

        self.cash_widget = QWidget()
        cash_layout = QVBoxLayout(self.cash_widget)
        cash_layout.setContentsMargins(0, 0, 0, 0)
        cash_layout.setSpacing(8)
        currency_label = QLabel("Moneda")
        currency_label.setObjectName("SectionTitle")
        cash_layout.addWidget(currency_label)
        self.currency_combo = QComboBox()
        self.currency_combo.addItems(["Pesos mexicanos (MXN)", "Dólares (USD)"])
        self.currency_combo.setMinimumHeight(38)
        self.currency_combo.currentTextChanged.connect(self.on_currency_changed)
        cash_layout.addWidget(self.currency_combo)

        self.exchange_widget = QWidget()
        exchange_layout = QHBoxLayout(self.exchange_widget)
        exchange_layout.setContentsMargins(0, 4, 0, 0)
        exchange_layout.setSpacing(10)
        exchange_label = QLabel("Tipo de cambio:")
        exchange_label.setObjectName("Hint")
        self.exchange_rate = QDoubleSpinBox()
        self.exchange_rate.setRange(0.01, 100.0)
        self.exchange_rate.setDecimals(2)
        self.exchange_rate.setValue(18.50)
        self.exchange_rate.setPrefix("$ ")
        self.exchange_rate.setSuffix(" MXN")
        self.exchange_rate.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        self.exchange_rate.setMinimumHeight(34)
        self.exchange_rate.setMaximumWidth(140)
        exchange_layout.addWidget(exchange_label)
        exchange_layout.addWidget(self.exchange_rate)
        exchange_layout.addStretch()
        self.exchange_widget.hide()
        cash_layout.addWidget(self.exchange_widget)

        self.conversion_hint = QLabel("La conversión se realizará automáticamente a la moneda del taller.")
        self.conversion_hint.setObjectName("Hint")
        cash_layout.addWidget(self.conversion_hint)

        self.reference_widget = QWidget()
        ref_layout = QVBoxLayout(self.reference_widget)
        ref_layout.setContentsMargins(0, 0, 0, 0)
        ref_layout.setSpacing(8)
        ref_label = QLabel("Referencia")
        ref_label.setObjectName("SectionTitle")
        ref_layout.addWidget(ref_label)
        self.reference_input = QLineEdit()
        self.reference_input.setPlaceholderText("Folio o número de referencia")
        self.reference_input.setMinimumHeight(38)
        ref_layout.addWidget(self.reference_input)

        self.payment_extra_layout.addWidget(self.cash_widget)
        self.reference_widget.hide()
        self.payment_extra_layout.addWidget(self.reference_widget)

        money_grid = QGridLayout()
        money_grid.setHorizontalSpacing(18)
        money_grid.setVerticalSpacing(12)
        money_grid.setContentsMargins(0, 6, 0, 0)
        cotizacion_label = QLabel("Cotización")
        cotizacion_label.setObjectName("SectionTitle")
        anticipo_label = QLabel("Anticipo")
        anticipo_label.setObjectName("SectionTitle")
        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(0, 9999999.99)
        self.price_input.setDecimals(2)
        self.price_input.setPrefix("$ ")
        self.price_input.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        self.price_input.setMinimumHeight(42)
        self.price_input.valueChanged.connect(self.update_balance)
        self.advance_input = QDoubleSpinBox()
        self.advance_input.setRange(0, 9999999.99)
        self.advance_input.setDecimals(2)
        self.advance_input.setPrefix("$ ")
        self.advance_input.setButtonSymbols(QDoubleSpinBox.ButtonSymbols.NoButtons)
        self.advance_input.setMinimumHeight(42)
        self.advance_input.valueChanged.connect(self.update_balance)
        money_grid.addWidget(cotizacion_label, 0, 0)
        money_grid.addWidget(self.price_input, 0, 1)
        money_grid.addWidget(anticipo_label, 1, 0)
        money_grid.addWidget(self.advance_input, 1, 1)
        money_grid.setColumnStretch(0, 1)
        money_grid.setColumnStretch(1, 3)
        payment_layout.addLayout(money_grid)

        balance_frame = QFrame()
        balance_frame.setStyleSheet("""
            QFrame {
                background: #F3ECFA;
                border: 1px solid #E1D3F1;
                border-radius: 10px;
            }
        """)
        balance_layout = QHBoxLayout(balance_frame)
        balance_layout.setContentsMargins(16, 12, 16, 12)
        balance_text = QLabel("Saldo restante")
        balance_text.setStyleSheet("font-size: 13px; color: #675579; font-weight: 600;")
        self.balance_label = QLabel("$ 0.00")
        self.balance_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.balance_label.setStyleSheet("font-size: 20px; color: #6C4AB6; font-weight: 700;")
        balance_layout.addWidget(balance_text)
        balance_layout.addStretch()
        balance_layout.addWidget(self.balance_label)
        payment_layout.addWidget(balance_frame)

        self.qr_check = QCheckBox("Incluir QR del expediente en la hoja de servicio")
        payment_layout.addWidget(self.qr_check)

        layout.addWidget(payment_card)
        layout.addStretch(1)
        return page

    def card(self):
        frame = QFrame()
        frame.setObjectName("Card")
        frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        return frame

    def on_client_type_changed(self):
        if self.radio_occasional.isChecked():
            self.occasional_widget.show()
            self.existing_widget.hide()
            self.prev_equipment_row.hide()
            self.selected_client_id = None
            self.client_info_label.hide()
        else:
            self.occasional_widget.hide()
            self.existing_widget.show()

    def search_client(self):
        query = self.client_search.text().strip()
        if not query:
            return
        try:
            from app.services.client_service import search_clients
            from app.services.device_service import get_devices_by_client

            clients = search_clients(query)
            if not clients:
                QMessageBox.warning(self, "Búsqueda", "No se encontró ningún cliente con ese criterio.")
                return

            client = clients[0]
            self.selected_client_id = client.id
            self.client_info_label.setText(f"Cliente: {client.name} (Tel: {getattr(client, 'phone', 'N/D')})")
            self.client_info_label.show()

            devices = get_devices_by_client(client.id)
            self.client_devices_cache = devices

            self.prev_equipment_combo.clear()
            self.prev_equipment_combo.addItem("— Seleccionar equipo anterior o registrar nuevo —", None)
            for dev in devices:
                self.prev_equipment_combo.addItem(f"{dev.brand} {dev.model} (IMEI/SN: {getattr(dev, 'notes', 'N/D')})", dev.id)

            self.prev_equipment_row.show()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al buscar cliente: {e}")

    def toggle_equipment(self):
        visible = self.extra_equipment_widget.isVisible()
        self.extra_equipment_widget.setVisible(not visible)
        self.more_equipment_button.setText(
            "+ Más datos del equipo" if visible else "− Ocultar datos del equipo"
        )

    def security_changed(self, value):
        self.security_input.hide()
        self.pattern_container.hide()
        if value in ("PIN", "Contraseña"):
            self.security_input.setPlaceholderText(
                "Escribe el PIN" if value == "PIN" else "Escribe la contraseña"
            )
            self.security_input.show()
        elif value == "Patrón":
            self.pattern_container.show()

    def update_balance(self):
        price = self.price_input.value()
        advance = self.advance_input.value()
        balance = max(price - advance, 0)
        self.balance_label.setText(f"$ {balance:,.2f}")

    def on_payment_method_changed(self, method):
        if method == "Efectivo":
            self.cash_widget.show()
            self.reference_widget.hide()
        else:
            self.cash_widget.hide()
            self.reference_widget.show()

    def on_currency_changed(self, text):
        if "USD" in text or "Dólares" in text:
            self.exchange_widget.show()
        else:
            self.exchange_widget.hide()

    def on_prev_equipment_selected(self, index):
        device_id = self.prev_equipment_combo.currentData()
        self.selected_device_id = device_id
        self.more_button.setVisible(device_id is not None)

        if device_id is not None:
            matched_dev = next((d for d in self.client_devices_cache if d.id == device_id), None)
            if matched_dev:
                self.brand_input.setText(getattr(matched_dev, "brand", ""))
                self.model_input.setText(getattr(matched_dev, "model", ""))
                notes_text = getattr(matched_dev, "notes", "") or ""
                self.imei_input.setText(notes_text)
        else:
            self.brand_input.clear()
            self.model_input.clear()
            self.imei_input.clear()
            self.imei2_input.clear()
            self.serial_input.clear()
            self.color_input.clear()

    def open_equipment_history(self):
        if not self.selected_device_id:
            return
        QMessageBox.information(
            self, "Historial del equipo", "Aquí se abrirá el Expediente completo:\n\n"
            "• Información del cliente\n"
            "• Historial de equipos reparados\n"
            "• Garantía vigente → verde\n"
            "• Garantía vencida → morado"
        )

    def next_page(self):
        if not self.validate_first_page():
            return
        self.current_page = 1
        self.page_one.hide()
        self.page_two.show()
        self.next_button.hide()
        self.previous_button.show()
        self.create_button.show()
        self.footer_hint.setText("Revisa el cobro antes de crear el expediente.")

    def previous_page(self):
        self.current_page = 0
        self.page_two.hide()
        self.page_one.show()
        self.previous_button.hide()
        self.create_button.hide()
        self.next_button.show()
        self.footer_hint.setText("Los campos opcionales pueden dejarse vacíos.")

    def validate_first_page(self):
        if not self.brand_input.text().strip():
            QMessageBox.warning(self, "Equipo", "Indica la marca del equipo.")
            self.brand_input.setFocus()
            return False
        if not self.model_input.text().strip():
            QMessageBox.warning(self, "Equipo", "Indica el modelo del equipo.")
            self.model_input.setFocus()
            return False
        if not self.failure_input.toPlainText().strip():
            QMessageBox.warning(self, "Servicio solicitado", "Describe la falla o solicitud.")
            self.failure_input.setFocus()
            return False
        security = self.security_combo.currentText()
        if security in ("PIN", "Contraseña") and not self.security_input.text().strip():
            QMessageBox.warning(self, "Seguridad", f"Escribe el {security.lower()}.")
            self.security_input.setFocus()
            return False
        if security == "Patrón" and len(self.pattern_widget.selected) < 4:
            QMessageBox.warning(self, "Patrón", "Dibuja un patrón con al menos 4 puntos.")
            return False
        return True

    def validate_payment(self):
        if self.price_input.value() <= 0:
            QMessageBox.warning(self, "Cobro", "Indica la cotización.")
            self.price_input.setFocus()
            return False
        if self.advance_input.value() > self.price_input.value():
            QMessageBox.warning(self, "Cobro", "El anticipo no puede ser mayor que la cotización.")
            self.advance_input.setFocus()
            return False
        return True

    def create_service(self):
        if not self.validate_payment():
            return
        try:
            from app.models.device import Device
            from app.models.service_order import ServiceOrder
            from app.models.client import Client
            from app.services.client_service import create_client
            from app.services.device_service import create_device
            from app.services.service_order_service import create_service_order

            client_id = self.selected_client_id
            client_name = self.client_name.text().strip() if self.radio_occasional.isChecked() else ""
            client_phone = self.client_phone.text().strip() if self.radio_occasional.isChecked() else ""

            if self.radio_occasional.isChecked():
                temp_client = Client(
                    name=client_name if client_name else "Cliente Ocasional",
                    phone=client_phone,
                    notes="Cliente ocasional (expediente temporal)"
                )
                client_id = create_client(temp_client)

            device_notes = []
            if self.imei_input.text().strip():
                device_notes.append(f"IMEI: {self.imei_input.text().strip()}")
            if self.imei2_input.text().strip():
                device_notes.append(f"IMEI 2: {self.imei2_input.text().strip()}")
            if self.serial_input.text().strip():
                device_notes.append(f"Serie: {self.serial_input.text().strip()}")
            if self.color_input.text().strip():
                device_notes.append(f"Color: {self.color_input.text().strip()}")

            if self.selected_device_id and not self.radio_occasional.isChecked():
                device_id = self.selected_device_id
            else:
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
                notes.append(f"Daños visibles: {damage}")
            if objects:
                notes.append(f"Objetos entregados: {objects}")
            if security_value:
                notes.append(f"Seguridad: {security}")

            payment_method = self.payment_combo.currentText()
            if payment_method == "Efectivo":
                currency = self.currency_combo.currentText()
                notes.append(f"Moneda: {currency}")
                if "USD" in currency or "Dólares" in currency:
                    notes.append(f"Tipo de cambio: {self.exchange_rate.value()}")
            else:
                reference = self.reference_input.text().strip()
                if reference:
                    notes.append(f"Referencia: {reference}")

            order = ServiceOrder(
                client_id=client_id,
                device_id=device_id,
                customer_name=client_name,
                customer_phone=client_phone,
                failure_description=full_failure,
                diagnosis="",
                technician="",
                status="RECIBIDO",
                price=self.price_input.value(),
                advance=self.advance_input.value(),
                balance=max(self.price_input.value() - self.advance_input.value(), 0),
                payment_method=payment_method,
                notes="\n".join(notes),
                include_qr=self.qr_check.isChecked(),
            )
            created = create_service_order(order)
            if created:
                QMessageBox.information(
                    self, "Expediente creado", f"El expediente {created.folio} se creó correctamente.",
                )
                self.finished.emit()
        except Exception as e:
            import traceback
            error_details = traceback.format_exc()
            print(error_details)
            QMessageBox.critical(self, "Error", f"No fue posible crear el expediente.\n\n{e}")

    def cancel(self):
        self.cancelled.emit()