from datetime import date, datetime

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout

from app.services.client_service import get_client
from app.services.device_service import get_device
from app.services.repair_type_service import get_repair_type
from app.services.service_order_service import get_service_order
from app.services.warranty_service import get_warranty_by_id
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog


class WarrantyDetailDialog(GlassDialog):
    def __init__(self, warranty_id: int, parent=None):
        super().__init__(parent, title="Garantía", window_controls=False)
        self.warranty_id = warranty_id
        self._pulse_on = False
        self.resize(780, 650)
        self.setMinimumSize(700, 580)
        self._build_ui()
        self._load_data()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(38, 34, 38, 34)
        root.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(14)

        icon = QFrame()
        icon.setFixedSize(48, 48)
        icon.setObjectName("warrantyIcon")
        icon_layout = QVBoxLayout(icon)
        icon_layout.setContentsMargins(0, 0, 0, 0)
        icon_label = QLabel("✓")
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setObjectName("warrantyIconText")
        icon_layout.addWidget(icon_label)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        eyebrow = QLabel("REGISTRO DE GARANTÍA")
        eyebrow.setObjectName("warrantyEyebrow")
        title = QLabel("Detalle de garantía")
        title.setObjectName("warrantyTitle")
        subtitle = QLabel("Consulta las condiciones con las que fue generada esta garantía.")
        subtitle.setObjectName("warrantySubtitle")
        subtitle.setWordWrap(True)
        title_box.addWidget(eyebrow)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        header.addWidget(icon)
        header.addLayout(title_box, 1)
        root.addLayout(header)

        self.status_box = QFrame()
        self.status_box.setObjectName("warrantyStatus")
        status_layout = QHBoxLayout(self.status_box)
        status_layout.setContentsMargins(16, 11, 16, 11)
        status_layout.setSpacing(10)
        self.status_dot = QLabel("●")
        self.status_dot.setObjectName("warrantyStatusDot")
        self.status_label = QLabel("—")
        self.status_label.setObjectName("warrantyStatusText")
        status_layout.addWidget(self.status_dot)
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        root.addWidget(self.status_box)

        info_card = GlassCard(radius=20, shadow=False, tint="soft")
        info_layout = QVBoxLayout(info_card)
        info_layout.setContentsMargins(20, 18, 20, 18)
        info_layout.setSpacing(12)
        section = QLabel("INFORMACIÓN DEL SERVICIO")
        section.setObjectName("warrantySection")
        info_layout.addWidget(section)

        self.info_grid = QGridLayout()
        self.info_grid.setHorizontalSpacing(30)
        self.info_grid.setVerticalSpacing(12)
        info_layout.addLayout(self.info_grid)
        root.addWidget(info_card)

        conditions_card = GlassCard(radius=20, shadow=False, tint="clear")
        conditions_layout = QVBoxLayout(conditions_card)
        conditions_layout.setContentsMargins(20, 18, 20, 18)
        conditions_layout.setSpacing(8)
        conditions_title = QLabel("CONDICIONES HISTÓRICAS")
        conditions_title.setObjectName("warrantySection")
        conditions_layout.addWidget(conditions_title)
        self.conditions = QLabel()
        self.conditions.setObjectName("warrantyConditions")
        self.conditions.setWordWrap(True)
        self.conditions.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        conditions_layout.addWidget(self.conditions)
        root.addWidget(conditions_card, 1)

        actions = QHBoxLayout()
        actions.addStretch()
        close = GlassButton("Cerrar", variant=GlassButton.GHOST)
        close.setFixedWidth(105)
        close.setFixedHeight(38)
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        root.addLayout(actions)

        self.setStyleSheet("""
            QFrame#warrantyIcon {
                background: rgba(147,103,207,32);
                border: 1px solid rgba(147,103,207,90);
                border-radius: 16px;
            }
            QLabel#warrantyIconText {
                color: #7955B8; font-size: 21px; font-weight: 800; background: transparent;
            }
            QLabel#warrantyEyebrow {
                color: #8D8299; font-size: 9px; font-weight: 800;
                letter-spacing: 1.5px; background: transparent;
            }
            QLabel#warrantyTitle {
                color: #292631; font-size: 26px; font-weight: 750; background: transparent;
            }
            QLabel#warrantySubtitle {
                color: #898391; font-size: 11px; background: transparent;
            }
            QFrame#warrantyStatus {
                background: rgba(147,103,207,28);
                border: 1px solid rgba(147,103,207,82);
                border-radius: 14px;
            }
            QLabel#warrantyStatusDot {
                color: #8E6CCF; font-size: 12px; background: transparent;
            }
            QLabel#warrantyStatusText {
                color: #65449D; font-size: 12px; font-weight: 800; background: transparent;
            }
            QLabel#warrantySection {
                color: #6F6678; font-size: 9px; font-weight: 800;
                letter-spacing: 1.2px; background: transparent;
            }
            QLabel#warrantyFieldLabel {
                color: #968D9D; font-size: 9px; font-weight: 700; background: transparent;
            }
            QLabel#warrantyFieldValue {
                color: #403849; font-size: 12px; font-weight: 600; background: transparent;
            }
            QLabel#warrantyConditions {
                color: #68606F; font-size: 12px; background: transparent;
            }
        """)

    def _load_data(self):
        warranty = get_warranty_by_id(self.warranty_id)
        if warranty is None:
            self.status_label.setText("GARANTÍA NO ENCONTRADA")
            self.info_grid.addWidget(self._field("Estado", "El registro de garantía no está disponible."), 0, 0, 1, 2)
            self.conditions.setText("")
            return

        order = get_service_order(warranty.service_order_id)
        client = get_client(order.client_id) if order and order.client_id else None
        device = get_device(order.device_id) if order and order.device_id else None

        repair_name = "Servicio no especificado"
        variant_name = ""
        if order and order.repair_type_id:
            repair = get_repair_type(order.repair_type_id)
            if repair:
                repair_name = repair.name
                if order.repair_variant_id:
                    variant = next((v for v in repair.variants if v.id == order.repair_variant_id), None)
                    if variant:
                        variant_name = variant.name

        expiration = self._parse_date(warranty.expires_at)
        today = date.today()
        expired = expiration is not None and today >= expiration
        days_remaining = (expiration - today).days if expiration else 0

        if expired:
            self.status_label.setText("VENCIDA")
            self.status_label.setStyleSheet("color:#A34F63; font-size:12px; font-weight:800; background:transparent;")
            self.status_dot.setStyleSheet("color:#C46674; font-size:12px; background:transparent;")
            self.status_box.setStyleSheet("background:rgba(196,102,116,28); border:1px solid rgba(196,102,116,92); border-radius:14px;")
        else:
            self.status_label.setText(f"EN GARANTÍA  ·  {days_remaining} día{'' if days_remaining == 1 else 's'} restantes")
            self._pulse_timer = QTimer(self)
            self._pulse_timer.timeout.connect(self._pulse_status)
            self._pulse_timer.start(1800)

        folio = order.folio if order else f"#{warranty.service_order_id}"
        client_name = client.name if client else (order.customer_name if order else "—")
        device_name = f"{device.brand} {device.model}".strip() if device else "Equipo no disponible"
        technician = order.technician if order else "—"
        service = repair_name + (f" · {variant_name}" if variant_name else "")

        fields = [
            ("Expediente", folio),
            ("Cliente", client_name),
            ("Equipo", device_name),
            ("Servicio", service),
            ("Técnico", technician or "—"),
            ("Duración", f"{warranty.warranty_days} días"),
            ("Inicio", self._format_date(warranty.starts_at)),
            ("Vencimiento", self._format_date(warranty.expires_at)),
        ]
        for index, (label, value) in enumerate(fields):
            self.info_grid.addWidget(self._field(label, value), index // 2, index % 2)

        self.conditions.setText(warranty.notes.strip() or "Sin condiciones adicionales registradas.")

    def _field(self, label, value):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        label_widget = QLabel(label.upper())
        label_widget.setObjectName("warrantyFieldLabel")
        value_widget = QLabel(str(value))
        value_widget.setObjectName("warrantyFieldValue")
        value_widget.setWordWrap(True)
        layout.addWidget(label_widget)
        layout.addWidget(value_widget)
        return widget

    def _pulse_status(self):
        if not self.isVisible() or self.status_label.text() == "VENCIDA":
            return
        self._pulse_on = not self._pulse_on
        alpha = 44 if self._pulse_on else 24
        self.status_box.setStyleSheet(f"background:rgba(147,103,207,{alpha}); border:1px solid rgba(147,103,207,92); border-radius:14px;")

    @staticmethod
    def _parse_date(value):
        try:
            return datetime.fromisoformat(value).date()
        except (TypeError, ValueError):
            return None

    @staticmethod
    def _format_date(value):
        try:
            return datetime.fromisoformat(value).strftime("%d/%m/%Y")
        except (TypeError, ValueError):
            return "—"
