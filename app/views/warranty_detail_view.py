from datetime import date, datetime

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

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
        self.resize(760, 640)
        self.setMinimumSize(680, 560)
        self._build_ui()
        self._load_data()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(38, 34, 38, 34)
        root.setSpacing(16)

        eyebrow = QLabel("DETALLE DE GARANTÍA")
        eyebrow.setObjectName("warrantyEyebrow")

        title = QLabel("Garantía")
        title.setObjectName("warrantyTitle")

        subtitle = QLabel(
            "Registro histórico de las condiciones con las que se generó esta garantía."
        )
        subtitle.setObjectName("warrantySubtitle")
        subtitle.setWordWrap(True)

        root.addWidget(eyebrow)
        root.addWidget(title)
        root.addWidget(subtitle)

        self.status_box = QFrame()
        self.status_box.setObjectName("warrantyStatus")
        status_layout = QHBoxLayout(self.status_box)
        status_layout.setContentsMargins(16, 12, 16, 12)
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
        info_layout.setSpacing(10)

        section = QLabel("INFORMACIÓN DEL SERVICIO")
        section.setObjectName("warrantySection")
        info_layout.addWidget(section)

        self.info = QLabel()
        self.info.setObjectName("warrantyInfo")
        self.info.setWordWrap(True)
        info_layout.addWidget(self.info)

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
        conditions_layout.addWidget(self.conditions)

        root.addWidget(conditions_card, 1)

        actions = QHBoxLayout()
        actions.setSpacing(10)
        actions.addStretch()

        close = GlassButton("Cerrar", variant=GlassButton.GHOST)
        close.setFixedWidth(105)
        close.setFixedHeight(38)
        close.clicked.connect(self.reject)

        actions.addWidget(close)
        root.addLayout(actions)

        self.setStyleSheet("""
            QLabel#warrantyEyebrow {
                color: #8D8299;
                font-size: 10px;
                font-weight: 800;
                letter-spacing: 1.4px;
                background: transparent;
            }

            QLabel#warrantyTitle {
                color: #292631;
                font-size: 27px;
                font-weight: 750;
                background: transparent;
            }

            QLabel#warrantySubtitle {
                color: #898391;
                font-size: 12px;
                background: transparent;
            }

            QFrame#warrantyStatus {
                background: rgba(147,103,207,28);
                border: 1px solid rgba(147,103,207,82);
                border-radius: 14px;
            }

            QLabel#warrantyStatusDot {
                color: #8E6CCF;
                font-size: 13px;
                background: transparent;
            }

            QLabel#warrantyStatusText {
                color: #65449D;
                font-size: 13px;
                font-weight: 800;
                background: transparent;
            }

            QLabel#warrantySection {
                color: #6F6678;
                font-size: 10px;
                font-weight: 800;
                letter-spacing: 1.1px;
                background: transparent;
            }

            QLabel#warrantyInfo {
                color: #4F4858;
                font-size: 13px;
                line-height: 1.45;
                background: transparent;
            }

            QLabel#warrantyConditions {
                color: #68606F;
                font-size: 12px;
                line-height: 1.45;
                background: transparent;
            }
        """)

    def _load_data(self):
        warranty = get_warranty_by_id(self.warranty_id)
        if warranty is None:
            self.status_label.setText("GARANTÍA NO ENCONTRADA")
            self.status_dot.setText("●")
            self.info.setText("El registro de garantía no está disponible.")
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
                    variant = next(
                        (v for v in repair.variants if v.id == order.repair_variant_id),
                        None,
                    )
                    if variant:
                        variant_name = variant.name

        expiration = self._parse_date(warranty.expires_at)
        today = date.today()
        expired = expiration is not None and today >= expiration
        days_remaining = (expiration - today).days if expiration else 0

        if expired:
            self.status_label.setText("VENCIDA")
            self.status_label.setStyleSheet(
                "color:#A34F63; font-size:13px; font-weight:800; background:transparent;"
            )
            self.status_dot.setStyleSheet(
                "color:#C46674; font-size:13px; background:transparent;"
            )
            self.status_box.setStyleSheet(
                "background:rgba(196,102,116,28); "
                "border:1px solid rgba(196,102,116,92); border-radius:14px;"
            )
        else:
            self.status_label.setText(
                f"EN GARANTÍA  ·  {days_remaining} día"
                f"{'' if days_remaining == 1 else 's'} restantes"
            )
            self._pulse_timer = QTimer(self)
            self._pulse_timer.timeout.connect(self._pulse_status)
            self._pulse_timer.start(1800)

        folio = order.folio if order else f"#{warranty.service_order_id}"
        client_name = client.name if client else (
            order.customer_name if order else "—"
        )
        device_name = (
            f"{device.brand} {device.model}".strip()
            if device else "Equipo no disponible"
        )
        technician = order.technician if order else "—"

        self.info.setText(
            f"<b>Expediente</b>  {folio}<br>"
            f"<b>Cliente</b>  {client_name}<br>"
            f"<b>Equipo</b>  {device_name}<br>"
            f"<b>Servicio</b>  {repair_name}"
            f"{' · ' + variant_name if variant_name else ''}<br>"
            f"<b>Técnico</b>  {technician or '—'}<br><br>"
            f"<b>Duración</b>  {warranty.warranty_days} días<br>"
            f"<b>Inicio</b>  {self._format_date(warranty.starts_at)}<br>"
            f"<b>Vencimiento</b>  {self._format_date(warranty.expires_at)}"
        )

        self.conditions.setText(
            warranty.notes.strip()
            or "Sin condiciones adicionales registradas."
        )

    def _pulse_status(self):
        if not self.isVisible() or self.status_label.text() == "VENCIDA":
            return

        self._pulse_on = not self._pulse_on
        alpha = 44 if self._pulse_on else 24

        self.status_box.setStyleSheet(
            f"background:rgba(147,103,207,{alpha}); "
            "border:1px solid rgba(147,103,207,92); border-radius:14px;"
        )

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
