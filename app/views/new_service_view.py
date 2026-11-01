from PySide6.QtCore import Qt, QPoint, Signal
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QComboBox, QDoubleSpinBox, QCheckBox, QFrame,
    QMessageBox, QDialog, QSizePolicy, QScrollArea, QRadioButton, QButtonGroup,
)

from app.ui.components.glass_message_box import GlassMessageBox
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_input import GlassInput
from app.ui.components.glass_selection import GlassRadioButton
from app.services.permission_service import has_permission
from app.services.repair_type_service import get_repair_types, get_repair_type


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
                painter.setPen(
                    QPen(QColor("#6C4AB6"), 3)
                )
                painter.setBrush(
                    QBrush(QColor("#6C4AB6"))
                )
                painter.drawEllipse(point, 14, 14)

                painter.setBrush(
                    QBrush(Qt.GlobalColor.white)
                )
                painter.setPen(
                    Qt.PenStyle.NoPen
                )
                painter.drawEllipse(point, 5, 5)

                if index == self.selected[0]:
                    painter.setPen(
                        QPen(QColor("#6C4AB6"))
                    )

                    font = QFont()
                    font.setBold(True)
                    font.setPointSize(8)
                    painter.setFont(font)

                    painter.drawText(
                        point.x() - 16,
                        point.y() - 18,
                        32,
                        14,
                        Qt.AlignmentFlag.AlignCenter,
                        "1",
                    )

            else:
                painter.setPen(
                    QPen(QColor("#CBB9E8"), 2)
                )
                painter.setBrush(
                    QBrush(Qt.GlobalColor.white)
                )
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

        index = self._point_at(
            event.position().toPoint()
        )

        if index is not None:
            self.drawing = True
            self.current_pos = event.position().toPoint()

            if index not in self.selected:
                self.selected.append(index)
                self.patternChanged.emit(
                    self.get_pattern()
                )

            self.update()

    def mouseMoveEvent(self, event):
        if not self.drawing:
            return

        pos = event.position().toPoint()
        self.current_pos = pos

        index = self._point_at(pos)

        if index is not None and index not in self.selected:
            self.selected.append(index)
            self.patternChanged.emit(
                self.get_pattern()
            )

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
        return "-".join(
            str(i + 1)
            for i in self.selected
        )


class NewServiceView(QWidget):
    finished = Signal()
    cancelled = Signal()

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or getattr(parent, "user", None) or {}

        self.parent_window = parent
        self.current_page = 0
        self.selected_client_id = None
        self.selected_device_id = None
        self.selected_repair_type_id = None
        self.selected_repair_variant_id = None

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

            QLabel#MoneyPrimary {
                font-size: 22px;
                font-weight: 700;
                color: #6C4AB6;
            }

            QLabel#MoneyEquivalent {
                font-size: 20px;
                font-weight: 700;
                color: #4F4560;
            }

            QLabel#BalanceEquivalent {
                font-size: 16px;
                font-weight: 700;
                color: #8066A4;
            }

            QFrame#Card {
                background: #FFFFFF;
                border: 1px solid #E5DDF0;
                border-radius: 12px;
            }

            QLineEdit,
            QTextEdit,
            QComboBox,
            QDoubleSpinBox {
                background: #FFFFFF;
                border: 1px solid #DCCFEA;
                border-radius: 8px;
                padding: 7px 11px;
                color: #202437;
                font-size: 12px;
                min-height: 34px;
            }

            QLineEdit:focus,
            QTextEdit:focus,
            QComboBox:focus,
            QDoubleSpinBox:focus {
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
        self.load_repair_catalog()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(40, 22, 40, 18)
        root.setSpacing(14)

        header = QGridLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setHorizontalSpacing(0)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title = QLabel("Nuevo expediente")
        title.setObjectName("Title")

        subtitle = QLabel(
            "Registra lo necesario. Los datos opcionales aparecen cuando los necesitas."
        )
        subtitle.setObjectName("Subtitle")

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        self.previous_button = GlassButton(
            "Cancelar",
            variant=GlassButton.SECONDARY,
        )
        self.previous_button.setObjectName("Secondary")
        self.previous_button.setMinimumWidth(135)
        self.previous_button.setMinimumHeight(44)
        self.previous_button.clicked.connect(
            self.footer_back_action
        )

        header.addWidget(
            self.previous_button,
            0,
            0,
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        )

        header.addLayout(title_box, 0, 1)
        header.setColumnStretch(0, 0)
        header.setColumnStretch(1, 1)

        root.addLayout(header)

        self.page_container = QWidget()
        page_layout = QVBoxLayout(self.page_container)
        page_layout.setContentsMargins(0, 0, 0, 0)

        self.page_one = self.build_expedient_page()
        self.page_two = self.build_payment_page()

        page_layout.addWidget(self.page_one)
        page_layout.addWidget(self.page_two)

        self.page_two.hide()
        root.addWidget(self.page_container, 1)

        footer = QHBoxLayout()

        self.footer_hint = QLabel(
            "Los campos opcionales pueden dejarse vacíos."
        )
        self.footer_hint.setObjectName("Hint")

        self.next_button = GlassButton(
            "Siguiente →",
            variant=GlassButton.PRIMARY,
        )
        self.next_button.setObjectName("Primary")
        self.next_button.setMinimumWidth(150)
        self.next_button.setMinimumHeight(44)
        self.next_button.clicked.connect(self.next_page)

        self.create_button = GlassButton("Crear expediente", variant=GlassButton.PRIMARY)
        self.create_button.setObjectName("Primary")
        self.create_button.setMinimumWidth(165)
        self.create_button.setMinimumHeight(44)
        self.create_button.clicked.connect(self.create_service)
        self.create_button.hide()

        footer.addWidget(self.footer_hint)
        footer.addStretch()
        footer.addWidget(self.next_button)
        footer.addWidget(self.create_button)

        root.addLayout(footer)

    def build_expedient_page(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        content = QWidget()

        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 8, 12, 24)
        layout.setSpacing(16)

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

        self.radio_occasional = GlassRadioButton("Ocasional")
        self.radio_existing = GlassRadioButton("Cliente existente")

        self.radio_occasional.setChecked(True)

        self.client_type_group = QButtonGroup(self)
        self.client_type_group.addButton(self.radio_occasional)
        self.client_type_group.addButton(self.radio_existing)

        self.radio_occasional.toggled.connect(
            self.on_client_type_changed
        )

        type_row.addWidget(self.radio_occasional)
        type_row.addSpacing(24)
        type_row.addWidget(self.radio_existing)
        type_row.addStretch()

        client_layout.addLayout(type_row)

        self.client_fields_container = QWidget()

        self.client_fields_layout = QVBoxLayout(
            self.client_fields_container
        )
        self.client_fields_layout.setContentsMargins(0, 4, 0, 0)
        self.client_fields_layout.setSpacing(8)

        self.occasional_widget = QWidget()

        occ_layout = QVBoxLayout(self.occasional_widget)
        occ_layout.setContentsMargins(0, 0, 0, 0)
        occ_layout.setSpacing(8)

        self.client_name = GlassInput()
        self.client_name.setPlaceholderText("Nombre del cliente")

        self.client_phone = GlassInput()
        self.client_phone.setPlaceholderText("Teléfono")

        occ_layout.addWidget(self.client_name)
        occ_layout.addWidget(self.client_phone)

        self.client_fields_layout.addWidget(
            self.occasional_widget
        )

        self.existing_widget = QWidget()

        exist_layout = QVBoxLayout(self.existing_widget)
        exist_layout.setContentsMargins(0, 0, 0, 0)
        exist_layout.setSpacing(8)

        self.client_search = GlassInput()
        self.client_search.setPlaceholderText(
            "Buscar por nombre o ID y presiona Enter..."
        )
        self.client_search.returnPressed.connect(
            self.search_client
        )

        exist_layout.addWidget(self.client_search)

        self.client_results_combo = GlassComboBox()
        self.client_results_combo.hide()
        self.client_results_combo.currentIndexChanged.connect(
            self.on_client_result_selected
        )

        exist_layout.addWidget(
            self.client_results_combo
        )

        self.client_info_label = QLabel("")
        self.client_info_label.setObjectName("Hint")
        self.client_info_label.hide()

        exist_layout.addWidget(self.client_info_label)

        self.existing_widget.hide()

        self.client_fields_layout.addWidget(
            self.existing_widget
        )

        client_layout.addWidget(
            self.client_fields_container
        )

        fingerprint_hint = QLabel(
            "Huella dactilar (próximamente)"
        )
        fingerprint_hint.setObjectName("Hint")

        client_layout.addWidget(fingerprint_hint)

        layout.addWidget(client_card)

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

        self.prev_equipment_combo = GlassComboBox()
        self.prev_equipment_combo.currentIndexChanged.connect(
            self.on_prev_equipment_selected
        )

        prev_layout.addWidget(
            self.prev_equipment_combo,
            1,
        )

        self.more_button = QPushButton("Más")
        self.more_button.setObjectName("SmallMore")
        self.more_button.clicked.connect(
            self.open_equipment_history
        )
        self.more_button.hide()

        prev_layout.addWidget(self.more_button)

        self.prev_equipment_row.hide()

        equipment_layout.addWidget(
            self.prev_equipment_row
        )

        equipment_fields = QHBoxLayout()
        equipment_fields.setSpacing(8)

        self.brand_input = GlassInput()
        self.brand_input.setPlaceholderText("Marca")

        self.model_input = GlassInput()
        self.model_input.setPlaceholderText("Modelo")

        equipment_fields.addWidget(self.brand_input)
        equipment_fields.addWidget(self.model_input)

        equipment_layout.addLayout(equipment_fields)

        self.extra_equipment_widget = QWidget()

        extra_layout = QGridLayout(
            self.extra_equipment_widget
        )
        extra_layout.setContentsMargins(0, 0, 0, 0)
        extra_layout.setHorizontalSpacing(8)
        extra_layout.setVerticalSpacing(8)

        self.imei_input = GlassInput()
        self.imei_input.setPlaceholderText("IMEI")

        self.imei2_input = GlassInput()
        self.imei2_input.setPlaceholderText("IMEI 2")

        self.serial_input = GlassInput()
        self.serial_input.setPlaceholderText(
            "Número de serie"
        )

        self.color_input = GlassInput()
        self.color_input.setPlaceholderText("Color")

        extra_layout.addWidget(
            self.imei_input,
            0,
            0,
        )
        extra_layout.addWidget(
            self.imei2_input,
            0,
            1,
        )
        extra_layout.addWidget(
            self.serial_input,
            1,
            0,
        )
        extra_layout.addWidget(
            self.color_input,
            1,
            1,
        )

        self.extra_equipment_widget.hide()

        equipment_layout.addWidget(
            self.extra_equipment_widget
        )

        self.more_equipment_button = QPushButton(
            "+ Más datos del equipo"
        )
        self.more_equipment_button.setObjectName("Link")
        self.more_equipment_button.clicked.connect(
            self.toggle_equipment
        )

        equipment_layout.addWidget(
            self.more_equipment_button
        )

        layout.addWidget(equipment_card)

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

        self.service_combo = GlassComboBox()
        self.service_combo.setPlaceholderText("Selecciona la reparación")
        self.service_combo.currentIndexChanged.connect(
            self.on_repair_type_changed
        )
        service_layout.addWidget(self.service_combo)

        self.variant_label = QLabel("Tipo / variante")
        self.variant_label.setObjectName("Hint")
        self.variant_label.hide()
        service_layout.addWidget(self.variant_label)

        self.variant_combo = GlassComboBox()
        self.variant_combo.setPlaceholderText("Selecciona la variante")
        self.variant_combo.currentIndexChanged.connect(
            self.on_repair_variant_changed
        )
        self.variant_combo.hide()
        service_layout.addWidget(self.variant_combo)

        self.failure_input = QTextEdit()
        self.failure_input.setPlaceholderText(
            "Describe la falla o solicitud..."
        )
        self.failure_input.setFixedHeight(72)

        service_layout.addWidget(
            self.failure_input
        )

        mid.addWidget(
            service_card,
            1,
        )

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

        self.security_combo = GlassComboBox()
        self.security_combo.addItems([
            "No",
            "PIN",
            "Contraseña",
            "Patrón",
        ])
        self.security_combo.currentTextChanged.connect(
            self.security_changed
        )

        security_layout.addWidget(
            self.security_combo
        )

        self.security_input = GlassInput()
        self.security_input.setPlaceholderText(
            "PIN o contraseña"
        )
        self.security_input.hide()

        security_layout.addWidget(
            self.security_input
        )

        self.pattern_container = QWidget()

        pattern_layout = QVBoxLayout(
            self.pattern_container
        )
        pattern_layout.setContentsMargins(0, 6, 0, 0)
        pattern_layout.setSpacing(6)

        pattern_hint = QLabel(
            "Dibuja el patrón (mín. 4 puntos)"
        )
        pattern_hint.setObjectName("Hint")
        pattern_hint.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        pattern_layout.addWidget(pattern_hint)

        self.pattern_widget = PatternWidget()
        self.pattern_widget.setMinimumHeight(190)
        self.pattern_widget.setMaximumHeight(220)

        pattern_layout.addWidget(
            self.pattern_widget,
            0,
            Qt.AlignmentFlag.AlignHCenter,
        )

        clear_row = QHBoxLayout()
        clear_row.addStretch()

        clear_pattern = QPushButton("Limpiar")
        clear_pattern.setObjectName("Link")
        clear_pattern.clicked.connect(
            self.pattern_widget.clear
        )

        clear_row.addWidget(clear_pattern)

        pattern_layout.addLayout(clear_row)

        self.pattern_container.hide()

        security_layout.addWidget(
            self.pattern_container
        )

        mid.addWidget(
            security_card,
            1,
        )

        layout.addLayout(mid)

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
        self.damage_input.setPlaceholderText(
            "Ej. Pantalla estrellada, golpes..."
        )
        self.damage_input.setFixedHeight(90)

        damage_layout.addWidget(
            self.damage_input
        )

        bottom.addWidget(
            damage_card,
            1,
        )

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
        self.objects_input.setPlaceholderText(
            "Ej. Funda, cargador, SIM..."
        )
        self.objects_input.setFixedHeight(90)

        objects_layout.addWidget(
            self.objects_input
        )

        bottom.addWidget(
            objects_card,
            1,
        )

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
        title.setStyleSheet(
            "font-size: 22px; font-weight: 700;"
        )

        subtitle = QLabel(
            "Define el precio y el anticipo antes de crear el expediente." if (has_permission(self.user, "services.price.quote") or has_permission(self.user, "services.price.override")) else "La cotización y el anticipo los establecerá un técnico o administrador."
        )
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

        self.payment_combo = GlassComboBox()
        self.payment_combo.addItems([
            "Efectivo",
            "Tarjeta",
            "Transferencia",
        ])
        self.payment_combo.setMinimumHeight(40)
        self.payment_combo.currentTextChanged.connect(
            self.on_payment_method_changed
        )

        payment_layout.addWidget(
            self.payment_combo
        )

        self.payment_extra_container = QWidget()

        self.payment_extra_layout = QVBoxLayout(
            self.payment_extra_container
        )
        self.payment_extra_layout.setContentsMargins(
            0,
            8,
            0,
            0,
        )
        self.payment_extra_layout.setSpacing(10)

        payment_layout.addWidget(
            self.payment_extra_container
        )

        self.cash_widget = QWidget()

        cash_layout = QVBoxLayout(
            self.cash_widget
        )
        cash_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )
        cash_layout.setSpacing(8)

        currency_label = QLabel("Moneda")
        currency_label.setObjectName("SectionTitle")

        cash_layout.addWidget(
            currency_label
        )

        self.currency_combo = GlassComboBox()
        self.currency_combo.addItems([
            "Pesos mexicanos (MXN)",
            "Dólares (USD)",
        ])
        self.currency_combo.setMinimumHeight(38)
        self.currency_combo.currentTextChanged.connect(
            self.on_currency_changed
        )

        cash_layout.addWidget(
            self.currency_combo
        )

        self.exchange_widget = QWidget()

        exchange_layout = QHBoxLayout(
            self.exchange_widget
        )
        exchange_layout.setContentsMargins(
            0,
            4,
            0,
            0,
        )
        exchange_layout.setSpacing(10)

        exchange_label = QLabel("Tipo de cambio:")
        exchange_label.setObjectName("Hint")

        self.exchange_rate = QDoubleSpinBox()
        self.exchange_rate.setRange(
            0.01,
            100.0,
        )
        self.exchange_rate.setDecimals(2)
        self.exchange_rate.setValue(18.50)
        self.exchange_rate.setPrefix("$ ")
        self.exchange_rate.setSuffix(" MXN")
        self.exchange_rate.setButtonSymbols(
            QDoubleSpinBox.ButtonSymbols.NoButtons
        )
        self.exchange_rate.setMinimumHeight(34)
        self.exchange_rate.setMaximumWidth(140)
        self.exchange_rate.valueChanged.connect(
            self.update_balance
        )

        exchange_layout.addWidget(
            exchange_label
        )
        exchange_layout.addWidget(
            self.exchange_rate
        )
        exchange_layout.addStretch()

        self.exchange_widget.hide()

        cash_layout.addWidget(
            self.exchange_widget
        )

        self.conversion_hint = QLabel("")
        self.conversion_hint.setObjectName("Hint")

        cash_layout.addWidget(
            self.conversion_hint
        )

        self.payment_extra_layout.addWidget(
            self.cash_widget
        )

        self.reference_widget = QWidget()
        self.reference_widget.hide()

        ref_layout = QVBoxLayout(
            self.reference_widget
        )
        ref_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )
        ref_layout.setSpacing(8)

        ref_label = QLabel("Referencia")
        ref_label.setObjectName("SectionTitle")

        ref_layout.addWidget(ref_label)

        self.reference_input = GlassInput()
        self.reference_input.setPlaceholderText(
            "Folio o número de referencia"
        )
        self.reference_input.setMinimumHeight(38)

        ref_layout.addWidget(
            self.reference_input
        )

        self.payment_extra_layout.addWidget(
            self.reference_widget
        )

        money_grid = QGridLayout()
        money_grid.setHorizontalSpacing(18)
        money_grid.setVerticalSpacing(12)
        money_grid.setContentsMargins(
            0,
            6,
            0,
            0,
        )

        cotizacion_label = QLabel("Cotización")
        cotizacion_label.setObjectName(
            "SectionTitle"
        )

        anticipo_label = QLabel("Anticipo")
        anticipo_label.setObjectName(
            "SectionTitle"
        )

        self.price_input = QDoubleSpinBox()
        self.price_input.setRange(
            0,
            9999999.99,
        )
        self.price_input.setDecimals(2)
        self.price_input.setPrefix("$ ")
        self.price_input.setButtonSymbols(
            QDoubleSpinBox.ButtonSymbols.NoButtons
        )
        self.price_input.setMinimumHeight(42)
        self.price_input.valueChanged.connect(
            self.update_balance
        )

        self.advance_input = QDoubleSpinBox()
        self.advance_input.setRange(
            0,
            9999999.99,
        )
        self.advance_input.setDecimals(2)
        self.advance_input.setPrefix("$ ")
        self.advance_input.setButtonSymbols(
            QDoubleSpinBox.ButtonSymbols.NoButtons
        )
        self.advance_input.setMinimumHeight(42)
        self.advance_input.valueChanged.connect(
            self.update_balance
        )

        can_set_quote = has_permission(self.user, "services.price.quote") or has_permission(self.user, "services.price.override")
        self.price_input.setEnabled(can_set_quote)
        self.advance_input.setEnabled(can_set_quote)
        if not can_set_quote:
            self.price_input.setToolTip("La cotización la establecerá un técnico o administrador.")
            self.advance_input.setToolTip("El anticipo se captura cuando exista una cotización autorizada.")

        self.price_equivalent = QLabel("")
        self.price_equivalent.setObjectName(
            "MoneyEquivalent"
        )
        self.price_equivalent.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.price_equivalent.setMinimumHeight(42)
        self.price_equivalent.setStyleSheet("""
            QLabel {
                background: #F3ECFA;
                border: 1px solid #E1D3F1;
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 20px;
                font-weight: 700;
                color: #4F4560;
            }
        """)
        self.price_equivalent.hide()

        self.advance_equivalent = QLabel("")
        self.advance_equivalent.setObjectName(
            "MoneyEquivalent"
        )
        self.advance_equivalent.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.advance_equivalent.setMinimumHeight(42)
        self.advance_equivalent.setStyleSheet("""
            QLabel {
                background: #F3ECFA;
                border: 1px solid #E1D3F1;
                border-radius: 8px;
                padding: 6px 12px;
                font-size: 20px;
                font-weight: 700;
                color: #4F4560;
            }
        """)
        self.advance_equivalent.hide()

        money_grid.addWidget(
            cotizacion_label,
            0,
            0,
        )
        money_grid.addWidget(
            self.price_input,
            0,
            1,
        )
        money_grid.addWidget(
            self.price_equivalent,
            0,
            2,
        )

        money_grid.addWidget(
            anticipo_label,
            1,
            0,
        )
        money_grid.addWidget(
            self.advance_input,
            1,
            1,
        )
        money_grid.addWidget(
            self.advance_equivalent,
            1,
            2,
        )

        money_grid.setColumnStretch(
            0,
            1,
        )
        money_grid.setColumnStretch(
            1,
            3,
        )
        money_grid.setColumnStretch(
            2,
            3,
        )

        payment_layout.addLayout(
            money_grid
        )

        balance_frame = QFrame()

        balance_frame.setStyleSheet("""
            QFrame {
                background: #F3ECFA;
                border: 1px solid #E1D3F1;
                border-radius: 10px;
            }
        """)

        balance_layout = QHBoxLayout(
            balance_frame
        )
        balance_layout.setContentsMargins(
            16,
            12,
            16,
            12,
        )

        balance_text = QLabel("Saldo restante")
        balance_text.setStyleSheet(
            "font-size: 13px; color: #675579; font-weight: 600;"
        )

        balance_values = QVBoxLayout()
        balance_values.setContentsMargins(
            0,
            0,
            0,
            0,
        )
        balance_values.setSpacing(2)

        self.balance_label = QLabel("$ 0.00 MXN")
        self.balance_label.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )
        self.balance_label.setStyleSheet(
            "font-size: 20px; color: #6C4AB6; font-weight: 700;"
        )

        self.balance_equivalent_box = QFrame()
        self.balance_equivalent_box.setStyleSheet("""
            QFrame {
                background: #FFFFFF;
                border: 1px solid #E1D3F1;
                border-radius: 7px;
            }
        """)

        balance_equivalent_layout = QHBoxLayout(
            self.balance_equivalent_box
        )
        balance_equivalent_layout.setContentsMargins(
            10,
            3,
            10,
            3,
        )

        self.balance_equivalent_label = QLabel(
            "$ 0.00 MXN"
        )
        self.balance_equivalent_label.setAlignment(
            Qt.AlignmentFlag.AlignRight |
            Qt.AlignmentFlag.AlignVCenter
        )
        self.balance_equivalent_label.setStyleSheet(
            "font-size: 16px; color: #8066A4; font-weight: 700;"
        )

        balance_equivalent_layout.addWidget(
            self.balance_equivalent_label
        )

        self.balance_equivalent_box.hide()

        balance_values.addWidget(
            self.balance_label
        )
        balance_values.addWidget(
            self.balance_equivalent_box,
            0,
            Qt.AlignmentFlag.AlignRight,
        )

        balance_layout.addWidget(
            balance_text
        )
        balance_layout.addStretch()
        balance_layout.addLayout(
            balance_values
        )

        payment_layout.addWidget(
            balance_frame
        )

        self.qr_check = QCheckBox(
            "Incluir QR del expediente en la hoja de servicio"
        )

        payment_layout.addWidget(
            self.qr_check
        )

        layout.addWidget(
            payment_card
        )
        layout.addStretch(1)

        self.on_currency_changed(
            self.currency_combo.currentText()
        )

        return page

    def card(self):
        frame = QFrame()
        frame.setObjectName("Card")
        frame.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Preferred,
        )
        return frame

    def on_client_type_changed(self):
        if self.radio_occasional.isChecked():
            self.occasional_widget.show()
            self.existing_widget.hide()
            self.prev_equipment_row.hide()

            self.selected_client_id = None
            self.selected_device_id = None

            self.client_search.clear()
            self.client_results_combo.clear()
            self.client_results_combo.hide()

            self.client_info_label.clear()
            self.client_info_label.hide()

            self.clear_equipment_fields()
            self.failure_input.clear()

        else:
            self.occasional_widget.hide()
            self.existing_widget.show()

    def search_client(self):
        from app.services.client_service import search_clients

        text = self.client_search.text().strip()

        # Cada nueva búsqueda inicia un nuevo contexto de cliente.
        self.selected_client_id = None
        self.selected_device_id = None

        self.client_results_combo.blockSignals(True)
        self.client_results_combo.clear()
        self.client_results_combo.blockSignals(False)

        self.client_info_label.clear()
        self.client_info_label.hide()

        self.prev_equipment_combo.blockSignals(True)
        self.prev_equipment_combo.clear()
        self.prev_equipment_combo.blockSignals(False)

        self.prev_equipment_row.hide()
        self.more_button.hide()

        self.clear_equipment_fields()
        self.failure_input.clear()

        if not text:
            self.client_results_combo.clear()
            self.client_results_combo.hide()
            self.client_info_label.clear()
            self.client_info_label.hide()
            return

        results = search_clients(text)

        self.client_results_combo.blockSignals(True)
        self.client_results_combo.clear()

        for client in results:
            name = client.name or f"Cliente #{client.id}"

            if client.phone:
                name += f" · {client.phone}"

            self.client_results_combo.addItem(
                name,
                client.id,
            )

        self.client_results_combo.blockSignals(False)

        if not results:
            self.selected_client_id = None
            self.selected_device_id = None
            self.prev_equipment_row.hide()

            self.client_info_label.setText(
                "No se encontró ningún cliente."
            )
            self.client_info_label.show()
            return

        self.client_results_combo.show()

        if len(results) == 1:
            self.client_results_combo.setCurrentIndex(0)
            self.on_client_result_selected(0)
        else:
            self.client_info_label.setText(
                f"{len(results)} clientes encontrados. Selecciona uno."
            )
            self.client_info_label.show()

    def on_client_result_selected(self, index):
        if index < 0:
            return

        client_id = self.client_results_combo.currentData()

        if not client_id:
            return

        from app.services.client_service import get_client

        client = get_client(client_id)

        if not client:
            return

        self.selected_client_id = client.id
        self.selected_device_id = None

        self.failure_input.clear()

        info = client.name or f"Cliente #{client.id}"

        if client.phone:
            info += f" · {client.phone}"

        self.client_info_label.setText(
            f"Cliente seleccionado: {info}"
        )
        self.client_info_label.show()

        self.load_client_devices()

    def load_client_devices(self):
        from app.services.device_service import get_devices_by_client

        if not self.selected_client_id:
            self.prev_equipment_row.hide()
            return

        devices = get_devices_by_client(
            self.selected_client_id
        )

        self.prev_equipment_combo.blockSignals(True)
        self.prev_equipment_combo.clear()

        self.prev_equipment_combo.addItem(
            "＋ Equipo nuevo",
            None,
        )

        for device in devices:
            parts = []

            if device.brand:
                parts.append(device.brand)

            if device.model:
                parts.append(device.model)

            label = " ".join(parts)

            if not label:
                label = f"Equipo #{device.id}"

            self.prev_equipment_combo.addItem(
                label,
                device.id,
            )

        self.prev_equipment_combo.blockSignals(False)

        self.prev_equipment_row.show()

        self.selected_device_id = None

        self.prev_equipment_combo.setCurrentIndex(0)

        self.clear_equipment_fields()

        self.more_button.hide()

    def clear_equipment_fields(self):
        self.brand_input.clear()
        self.model_input.clear()
        self.imei_input.clear()
        self.imei2_input.clear()
        self.serial_input.clear()
        self.color_input.clear()

    def populate_equipment_fields(self, device):
        self.brand_input.setText(
            device.brand or ""
        )

        self.model_input.setText(
            device.model or ""
        )

        self.imei_input.setText(
            device.imei or ""
        )

        self.imei2_input.setText(
            device.imei2 or ""
        )

        self.serial_input.setText(
            device.serial_number or ""
        )

        self.color_input.setText(
            device.color or ""
        )

    def toggle_equipment(self):
        visible = self.extra_equipment_widget.isVisible()

        self.extra_equipment_widget.setVisible(
            not visible
        )

        self.more_equipment_button.setText(
            "+ Más datos del equipo"
            if visible
            else "− Ocultar datos del equipo"
        )

    def security_changed(self, value):
        self.security_input.hide()
        self.pattern_container.hide()

        if value in ("PIN", "Contraseña"):
            self.security_input.setPlaceholderText(
                "Escribe el PIN"
                if value == "PIN"
                else "Escribe la contraseña"
            )
            self.security_input.show()

        elif value == "Patrón":
            self.pattern_container.show()

    def _is_secondary_currency(self):
        return "USD" in self.currency_combo.currentText()

    def _currency_code(self):
        return (
            "USD"
            if self._is_secondary_currency()
            else "MXN"
        )

    def _format_money(self, amount, code):
        return f"$ {amount:,.2f} {code}"

    def update_balance(self):
        price = self.price_input.value()
        advance = self.advance_input.value()

        balance = max(
            price - advance,
            0,
        )

        currency = self._currency_code()

        self.price_input.setSuffix(
            f" {currency}"
        )
        self.advance_input.setSuffix(
            f" {currency}"
        )

        self.balance_label.setText(
            self._format_money(
                balance,
                currency,
            )
        )

        if self._is_secondary_currency():
            rate = self.exchange_rate.value()

            if rate <= 0:
                rate = 1

            price_mxn = price * rate
            advance_mxn = advance * rate
            balance_mxn = balance * rate

            self.price_equivalent.setText(
                self._format_money(
                    price_mxn,
                    "MXN",
                )
            )

            self.advance_equivalent.setText(
                self._format_money(
                    advance_mxn,
                    "MXN",
                )
            )

            self.balance_equivalent_label.setText(
                self._format_money(
                    balance_mxn,
                    "MXN",
                )
            )

            self.price_equivalent.show()
            self.advance_equivalent.show()
            self.balance_equivalent_box.show()

        else:
            self.price_equivalent.hide()
            self.advance_equivalent.hide()
            self.balance_equivalent_box.hide()

    def on_payment_method_changed(self, method):
        if method == "Efectivo":
            self.reference_widget.hide()
        else:
            self.reference_widget.show()

        self.cash_widget.show()

    def on_currency_changed(self, text):
        secondary = (
            "USD" in text
            or "Dólares" in text
        )

        self.exchange_widget.setVisible(
            secondary
        )

        if secondary:
            self.conversion_hint.setText(
                "El monto equivalente es solo una referencia para el cobro."
            )
        else:
            self.conversion_hint.setText("")

        self.update_balance()

    def on_prev_equipment_selected(self, index):
        device_id = self.prev_equipment_combo.currentData()

        self.selected_device_id = device_id

        self.more_button.setVisible(
            device_id is not None
        )

        if device_id is None:
            self.clear_equipment_fields()
            return

        from app.services.device_service import get_device

        device = get_device(device_id)

        if not device:
            self.clear_equipment_fields()
            return

        self.populate_equipment_fields(device)

    def open_equipment_history(self):
        if not self.selected_device_id:
            return

        from app.services.service_order_service import get_service_orders
        from app.services.warranty_service import get_current_warranty

        orders = [
            order for order in get_service_orders()
            if order.device_id == self.selected_device_id
        ]
        orders.sort(
            key=lambda order: (order.received_at or order.created_at or "", order.id or 0),
            reverse=True,
        )
        if not orders:
            GlassMessageBox.information(
                self, "Historial del equipo",
                "Este equipo todavía no tiene expedientes registrados.",
            )
            return

        lines = []
        for order in orders[:20]:
            warranty = get_current_warranty(order.id)
            warranty_text = "Sin garantía vigente"
            if warranty:
                warranty_text = (
                    f"Garantía hasta {warranty.expires_at or 'fecha no disponible'}"
                )
            lines.append(
                f"{order.folio} · {order.status}\n"
                f"{order.failure_description or 'Servicio no especificado'}\n"
                f"Recibido: {order.received_at or order.created_at or '—'} · "
                f"{warranty_text}"
            )

        message = "\n\n".join(lines)
        if len(orders) > 20:
            message += f"\n\nSe muestran los 20 más recientes de {len(orders)} expedientes."

        latest_order_id = orders[0].id
        open_latest = GlassMessageBox.question(
            self,
            "Historial del equipo",
            message + "\n\n¿Deseas abrir el expediente más reciente?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if open_latest == QMessageBox.StandardButton.Yes:
            window = self.window()
            services_page = getattr(window, "services_page", None)
            if services_page is not None and hasattr(window, "change_page"):
                window.change_page(2)
                services_page.open_expediente_by_id(latest_order_id)
            else:
                GlassMessageBox.warning(
                    self, "No se pudo abrir el expediente",
                    "El módulo de Servicios no está disponible en esta ventana.",
                )

    def next_page(self):
        if not self.validate_first_page():
            return

        self.current_page = 1

        self.page_one.hide()
        self.page_two.show()

        self.next_button.hide()
        self.previous_button.show()
        self.previous_button.setText("← Anterior")
        self.create_button.show()

        self.footer_hint.setText("")

        self.update_balance()

    def footer_back_action(self):
        if self.current_page == 0:
            self.cancel()
            return

        self.previous_page()

    def previous_page(self):
        self.current_page = 0

        self.page_two.hide()
        self.page_one.show()

        self.previous_button.show()
        self.previous_button.setText("Cancelar")
        self.create_button.hide()
        self.next_button.show()

        self.footer_hint.setText(
            "Los campos opcionales pueden dejarse vacíos."
        )

    def validate_first_page(self):
        if not self.brand_input.text().strip():
            GlassMessageBox.warning(
                self,
                "Equipo",
                "Indica la marca del equipo.",
            )
            self.brand_input.setFocus()
            return False

        if not self.model_input.text().strip():
            GlassMessageBox.warning(
                self,
                "Equipo",
                "Indica el modelo del equipo.",
            )
            self.model_input.setFocus()
            return False

        if not self.failure_input.toPlainText().strip():
            GlassMessageBox.warning(
                self,
                "Servicio solicitado",
                "Describe la falla o solicitud.",
            )
            self.failure_input.setFocus()
            return False

        security = self.security_combo.currentText()

        if (
            security in ("PIN", "Contraseña")
            and not self.security_input.text().strip()
        ):
            GlassMessageBox.warning(
                self,
                "Seguridad",
                f"Escribe el {security.lower()}.",
            )
            self.security_input.setFocus()
            return False

        if (
            security == "Patrón"
            and len(self.pattern_widget.selected) < 4
        ):
            GlassMessageBox.warning(
                self,
                "Patrón",
                "Dibuja un patrón con al menos 4 puntos.",
            )
            return False

        return True

    def validate_payment(self):
        can_set_quote = has_permission(self.user, "services.price.quote") or has_permission(self.user, "services.price.override")
        if not can_set_quote:
            self.price_input.setValue(0)
            self.advance_input.setValue(0)
            return True

        if self.price_input.value() <= 0:
            GlassMessageBox.warning(self, "Cobro", "Indica la cotización.")
            self.price_input.setFocus()
            return False

        if self.advance_input.value() > self.price_input.value():
            GlassMessageBox.warning(self, "Cobro", "El anticipo no puede ser mayor que la cotización.")
            self.advance_input.setFocus()
            return False

        return True

    def prefill_from_order(self, order):
        """Prepara el formulario para crear una nueva reparación del mismo cliente/equipo."""
        if order is None:
            return

        from app.services.client_service import get_client
        from app.services.device_service import get_device

        client = get_client(order.client_id) if order.client_id else None
        device = get_device(order.device_id) if order.device_id else None
        if client is None or device is None:
            raise ValueError("No se pudo recuperar el cliente y equipo de la reparación anterior.")

        self.radio_existing.setChecked(True)
        self.selected_client_id = client.id
        self.selected_device_id = device.id

        self.client_search.setText(client.name or "")
        self.client_results_combo.blockSignals(True)
        self.client_results_combo.clear()
        self.client_results_combo.addItem(client.name or f"Cliente #{client.id}", client.id)
        self.client_results_combo.setCurrentIndex(0)
        self.client_results_combo.show()
        self.client_results_combo.blockSignals(False)

        info = client.name or f"Cliente #{client.id}"
        if client.phone:
            info += f" · {client.phone}"
        self.client_info_label.setText(f"Cliente seleccionado: {info}")
        self.client_info_label.show()

        self.load_client_devices()
        device_index = self.prev_equipment_combo.findData(device.id)
        if device_index >= 0:
            self.prev_equipment_combo.setCurrentIndex(device_index)
        else:
            self.selected_device_id = device.id
            self.populate_equipment_fields(device)

        self.failure_input.clear()
        self.service_combo.setCurrentIndex(0)
        self.price_input.setValue(0)
        self.advance_input.setValue(0)
        self.current_page = 0
        self.update_balance()

    def load_repair_catalog(self):
        if not hasattr(self, "service_combo"):
            return
        self.service_combo.clear()
        self.variant_combo.clear()
        self.selected_repair_type_id = None
        self.selected_repair_variant_id = None
        for repair in get_repair_types(active_only=True):
            self.service_combo.addItem(repair.name, repair.id)
        if self.service_combo.count() > 0:
            self.service_combo.setCurrentIndex(0)

    def on_repair_type_changed(self, *_):
        self.selected_repair_type_id = self.service_combo.currentData()
        self.selected_repair_variant_id = None
        self.variant_combo.clear()
        if self.selected_repair_type_id is None:
            self.variant_label.hide()
            self.variant_combo.hide()
            return
        repair = get_repair_type(self.selected_repair_type_id)
        if repair is None or not repair.has_variants:
            self.variant_label.hide()
            self.variant_combo.hide()
            return
        for variant in repair.variants:
            if variant.active:
                self.variant_combo.addItem(variant.name, variant.id)
        self.variant_label.show()
        self.variant_combo.show()
        if self.variant_combo.count() == 1:
            self.variant_combo.setCurrentIndex(0)

    def on_repair_variant_changed(self, *_):
        self.selected_repair_variant_id = self.variant_combo.currentData()

    def create_service(self):
        if not has_permission(self.user, "services.create"):
            from app.ui.components.glass_message_box import GlassMessageBox
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para crear expedientes de reparación.")
            return

        if not self.validate_payment():
            return

        confirmation = GlassMessageBox.question(
            self,
            "Confirmar expediente",
            (
                "¿Estás seguro de que los datos son correctos?\n\n"
                "Al confirmar se creará el expediente con los datos capturados."
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if confirmation != QMessageBox.Yes:
            return

        try:
            from app.models.client import Client
            from app.models.device import Device
            from app.models.service_order import ServiceOrder
            from app.services.client_service import create_client
            from app.services.device_service import create_device
            from app.services.service_order_service import (
                create_service_order,
            )

            client_name = (
                self.client_name.text().strip()
                if self.radio_occasional.isChecked()
                else ""
            )

            client_phone = (
                self.client_phone.text().strip()
                if self.radio_occasional.isChecked()
                else ""
            )

            if self.radio_occasional.isChecked():
                client = Client(
                    name=client_name,
                    phone=client_phone,
                )
                client_id = create_client(client)

            else:
                client_id = self.selected_client_id

            if not client_id:
                raise ValueError(
                    "No se pudo identificar al cliente."
                )

            device_notes = []

            if self.selected_device_id:
                device_id = self.selected_device_id

            else:
                device = Device(
                    client_id=client_id,
                    brand=self.brand_input.text().strip(),
                    model=self.model_input.text().strip(),
                    imei=self.imei_input.text().strip(),
                    imei2=self.imei2_input.text().strip(),
                    serial_number=self.serial_input.text().strip(),
                    color=self.color_input.text().strip(),
                    notes="\n".join(device_notes),
                )

                device_id = create_device(device)

            security = self.security_combo.currentText()

            if security == "No":
                security_value = ""

            elif security == "Patrón":
                security_value = (
                    self.pattern_widget.get_pattern()
                )

            else:
                security_value = (
                    self.security_input.text().strip()
                )

            service_type = (
                self.service_combo.currentText()
            )

            failure = (
                self.failure_input.toPlainText().strip()
            )

            full_failure = (
                f"{service_type}: {failure}"
            )

            notes = []

            damage = (
                self.damage_input.toPlainText().strip()
            )

            objects = (
                self.objects_input.toPlainText().strip()
            )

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

            payment_method = (
                self.payment_combo.currentText()
            )

            currency_code = self._currency_code()

            reference = (
                self.reference_input.text().strip()
            )

            if (
                payment_method != "Efectivo"
                and reference
            ):
                notes.append(
                    f"Referencia: {reference}"
                )

            if self.selected_repair_type_id is None:
                raise ValueError("Selecciona el tipo de reparación.")

            selected_repair = get_repair_type(self.selected_repair_type_id)
            if selected_repair is None or not selected_repair.active:
                raise ValueError("La reparación seleccionada ya no está disponible.")

            if selected_repair.has_variants and self.selected_repair_variant_id is None:
                raise ValueError("Selecciona la variante de la reparación.")

            order = ServiceOrder(
                client_id=client_id,
                device_id=device_id,
                repair_type_id=self.selected_repair_type_id,
                repair_variant_id=self.selected_repair_variant_id,
                customer_name=client_name,
                customer_phone=client_phone,
                failure_description=full_failure,
                diagnosis="",
                technician="",
                status="RECIBIDO",
                price=self.price_input.value(),
                advance=self.advance_input.value(),
                balance=max(
                    self.price_input.value()
                    - self.advance_input.value(),
                    0,
                ),
                currency_code=currency_code,
                payment_method=payment_method,
                notes="\n".join(notes),
                include_qr=self.qr_check.isChecked(),
            )

            created = create_service_order(order)

            if created:
                GlassMessageBox.information(
                    self,
                    "Expediente creado",
                    f"El expediente {created.folio} se creó correctamente.",
                )

                self.finished.emit()

        except Exception as e:
            GlassMessageBox.critical(
                self,
                "Error",
                f"No fue posible crear el expediente.\n\n{e}",
            )

    def cancel(self):
        self.cancelled.emit()
