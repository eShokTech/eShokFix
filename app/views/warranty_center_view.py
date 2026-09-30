from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from app.services.service_order_service import get_service_order
from app.services.warranty_service import get_service_order_warranties
from app.ui.components.glass_button import GlassButton
from app.views.warranty_detail_view import WarrantyDetailDialog


class WarrantyCenterView(QWidget):
    back_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("warrantyCenterView")
        self._build_ui()
        self._load_warranties()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(12)

        header = QHBoxLayout()
        header.setSpacing(12)

        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(125)
        back.clicked.connect(self.back_requested.emit)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel("Garantías")
        title.setObjectName("warrantyCenterTitle")
        subtitle = QLabel(
            "Consulta las garantías aplicadas. Doble clic sobre una para abrir su detalle completo."
        )
        subtitle.setObjectName("warrantyCenterSubtitle")
        subtitle.setWordWrap(True)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        header.addWidget(back)
        header.addLayout(title_box, 1)
        root.addLayout(header)

        self.list_widget = QListWidget()
        self.list_widget.setObjectName("warrantyList")
        self.list_widget.itemDoubleClicked.connect(self._open_selected)
        root.addWidget(self.list_widget, 1)

        self.setStyleSheet("""
            QWidget#warrantyCenterView { background: transparent; }\n            QLabel#warrantyCenterTitle { color: #292631; font-size: 25px; font-weight: 700; }
            QLabel#warrantyCenterSubtitle { color: #898391; font-size: 12px; }
            QListWidget#warrantyList {
                background: rgba(255,255,255,92);
                border: 1px solid rgba(205,190,221,105);
                border-radius: 16px;
                padding: 8px; color: #4F4858; font-size: 13px;
            }
            QListWidget#warrantyList::item { padding: 13px 12px; border-radius: 10px; margin: 2px; }
            QListWidget#warrantyList::item:hover { background: rgba(147,103,207,24); }
            QListWidget#warrantyList::item:selected { background: rgba(147,103,207,42); color: #4F3970; }
        """)

    def _load_warranties(self):
        self.list_widget.clear()
        warranties = get_service_order_warranties()
        if not warranties:
            self.list_widget.addItem("No hay garantías registradas todavía.")
            return
        for warranty in warranties:
            order = get_service_order(warranty.service_order_id)
            folio = order.folio if order else f"#{warranty.service_order_id}"
            expiration = self._format_date(warranty.expires_at)
            item = QListWidgetItem(
                f"{folio}    •    Vence {expiration}    •    {warranty.warranty_days} días"
            )
            item.setData(Qt.ItemDataRole.UserRole, warranty.id)
            self.list_widget.addItem(item)

    def _open_selected(self, item):
        warranty_id = item.data(Qt.ItemDataRole.UserRole)
        if warranty_id:
            WarrantyDetailDialog(warranty_id, self).exec()

    @staticmethod
    def _format_date(value):
        try:
            return datetime.fromisoformat(value).strftime("%d/%m/%Y")
        except (TypeError, ValueError):
            return "—"
