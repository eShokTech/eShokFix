from datetime import date, datetime

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

from app.services.client_service import get_client
from app.services.device_service import get_device
from app.services.repair_type_service import get_repair_type
from app.services.service_order_service import get_service_order
from app.services.warranty_service import get_warranty_by_id
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_dialog import GlassDialog


class WarrantyDetailDialog(GlassDialog):
    def __init__(self, warranty_id: int, parent=None):
        super().__init__(parent, title="Garantía", window_controls=False)
        self.warranty_id = warranty_id
        self._pulse_on = False
        self.resize(720, 600)
        self._build_ui()
        self._load_data()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(36, 30, 36, 30)
        root.setSpacing(12)

        title = QLabel("Garantía")
        title.setObjectName("warrantyTitle")
        root.addWidget(title)

        subtitle = QLabel(
            "Detalle histórico de la garantía aplicada al expediente."
        )
        subtitle.setObjectName("warrantySubtitle")
        subtitle.setWordWrap(True)
        root.addWidget(subtitle)

        self.status_box = QFrame()
        self.status_box.setObjectName("warrantyStatus")
        status_layout = QHBoxLayout(self.status_box)
        status_layout.setContentsMargins(18, 12, 18, 12)
        self.status_label = QLabel("—")
        self.status_label.setObjectName("warrantyStatusText")
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()
        root.addWidget(self.status_box)

        self.info = QLabel()
        self.info.setObjectName("warrantyInfo")
        self.info.setWordWrap(True)
        root.addWidget(self.info, 1)

        self.conditions = QLabel()
        self.conditions.setObjectName("warrantyConditions")
        self.conditions.setWordWrap(True)
        root.addWidget(self.conditions)

        actions = QHBoxLayout()
        actions.addStretch()
        close = GlassButton("Cerrar", variant=GlassButton.SECONDARY)
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        root.addLayout(actions)

        self.setStyleSheet("""
            QLabel#warrantyTitle { color: #292631; font-size: 25px; font-weight: 700; }
            QLabel#warrantySubtitle { color: #898391; font-size: 12px; }
            QFrame#warrantyStatus {
                background: rgba(147,103,207,34);
                border: 1px solid rgba(147,103,207,100);
                border-radius: 16px;
            }
            QLabel#warrantyStatusText { color: #6C4AB6; font-size: 15px; font-weight: 800; }
            QLabel#warrantyInfo { color: #4F4858; font-size: 13px; }
            QLabel#warrantyConditions {
                color: #716978; font-size: 12px; padding: 12px 14px;
                background: rgba(255,255,255,100);
                border: 1px solid rgba(205,190,221,90);
                border-radius: 12px;
            }
        """)

    def _load_data(self):
        warranty = get_warranty_by_id(self.warranty_id)
        if warranty is None:
            self.status_label.setText("GARANTÍA NO ENCONTRADA")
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
                "color: #A34F63; font-size: 15px; font-weight: 800;"
            )
            self.status_box.setStyleSheet(
                "QFrame#warrantyStatus { background: rgba(196,102,116,34); "
                "border: 1px solid rgba(196,102,116,115); border-radius: 16px; }"
            )
        else:
            self.status_label.setText(
                f"EN GARANTÍA  •  {days_remaining} día"
                f"{'' if days_remaining == 1 else 's'} restantes"
            )
            self._pulse_timer = QTimer(self)
            self._pulse_timer.timeout.connect(self._pulse_status)
            self._pulse_timer.start(1800)

        folio = order.folio if order else f"#{warranty.service_order_id}"
        client_name = client.name if client else (order.customer_name if order else "—")
        device_name = f"{device.brand} {device.model}".strip() if device else "Equipo no disponible"
        technician = order.technician if order else "—"

        self.info.setText(
            f"<b>Expediente:</b> {folio}<br>"
            f"<b>Cliente:</b> {client_name}<br>"
            f"<b>Equipo:</b> {device_name}<br>"
            f"<b>Servicio:</b> {repair_name}"
            f"{' · ' + variant_name if variant_name else ''}<br>"
            f"<b>Técnico:</b> {technician or '—'}<br><br>"
            f"<b>Duración:</b> {warranty.warranty_days} días<br>"
            f"<b>Inicio:</b> {self._format_date(warranty.starts_at)}<br>"
            f"<b>Vencimiento:</b> {self._format_date(warranty.expires_at)}<br>"
            f"<b>Estado:</b> {'Vencida' if expired else 'En garantía'}"
        )
        self.conditions.setText(
            "<b>Condiciones históricas</b><br>"
            + (warranty.notes.strip() or "Sin condiciones adicionales registradas.")
        )

    def _pulse_status(self):
        if not self.isVisible() or self.status_label.text() == "VENCIDA":
            return
        self._pulse_on = not self._pulse_on
        alpha = 58 if self._pulse_on else 30
        self.status_box.setStyleSheet(
            f"QFrame#warrantyStatus {{ background: rgba(147,103,207,{alpha}); "
            "border: 1px solid rgba(147,103,207,105); border-radius: 16px; }}"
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
