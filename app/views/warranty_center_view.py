from datetime import datetime

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QVBoxLayout, QWidget,
)

from app.services.service_order_service import get_service_order
from app.services.warranty_service import get_service_order_warranties
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.views.warranty_detail_view import WarrantyDetailDialog


class WarrantyCenterView(QWidget):
    back_requested = Signal()

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or getattr(parent, "user", None) or {}
        self.setObjectName("warrantyCenterView")
        self._row_items = {}
        self._build_ui()
        self._load_warranties()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(16)
        header = QHBoxLayout(); header.setSpacing(12)
        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(125); back.clicked.connect(self.back_requested.emit)
        title_box = QVBoxLayout(); title_box.setSpacing(3)
        title = QLabel("Garantías"); title.setObjectName("warrantyCenterTitle")
        subtitle = QLabel("Consulta el historial de garantías aplicadas a tus expedientes.")
        subtitle.setObjectName("warrantyCenterSubtitle"); subtitle.setWordWrap(True)
        title_box.addWidget(title); title_box.addWidget(subtitle)
        header.addWidget(back); header.addLayout(title_box, 1); root.addLayout(header)

        summary = QHBoxLayout(); summary.setSpacing(10)
        self.count_label = QLabel("0 garantías"); self.count_label.setObjectName("warrantyCount")
        summary.addWidget(self.count_label); summary.addStretch()
        hint = QLabel("Pasa el mouse, selecciona o abre para ver el detalle")
        hint.setObjectName("warrantyHint"); summary.addWidget(hint); root.addLayout(summary)

        self.list_widget = QListWidget(); self.list_widget.setObjectName("warrantyList")
        self.list_widget.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.list_widget.itemDoubleClicked.connect(self._open_selected)
        self.list_widget.itemSelectionChanged.connect(self._sync_selected_rows)
        root.addWidget(self.list_widget, 1)

        self.setStyleSheet("""
            QWidget#warrantyCenterView { background: transparent; }
            QLabel#warrantyCenterTitle { color:#292631; font-size:27px; font-weight:750; background:transparent; }
            QLabel#warrantyCenterSubtitle { color:#898391; font-size:12px; background:transparent; }
            QLabel#warrantyCount { color:#6C4AB6; font-size:12px; font-weight:700; background:rgba(147,103,207,18); border:1px solid rgba(147,103,207,55); border-radius:10px; padding:6px 10px; }
            QLabel#warrantyHint { color:#9A94A1; font-size:11px; background:transparent; }
            QListWidget#warrantyList { background:transparent; border:none; padding:2px; outline:none; }
            QListWidget#warrantyList::item { background:transparent; border:none; padding:0; margin:0 0 8px 0; }
            QListWidget#warrantyList::item:selected { background:transparent; }
        """)

    def refresh_data(self):
        """Recarga la lista después de una entrega o nueva garantía."""
        self._load_warranties()

    def _load_warranties(self):
        self.list_widget.clear(); self._row_items.clear()
        warranties = get_service_order_warranties()
        self.count_label.setText(f"{len(warranties)} garantía{'' if len(warranties) == 1 else 's'}")
        if not warranties:
            empty = GlassCard(radius=18, shadow=False, tint="soft")
            layout = QVBoxLayout(empty); layout.setContentsMargins(22,22,22,22)
            title = QLabel("Sin garantías registradas")
            title.setStyleSheet("color:#403849; font-size:14px; font-weight:700; background:transparent;")
            text = QLabel("Las garantías aparecerán aquí cuando se genere una desde el POS técnico.")
            text.setWordWrap(True); text.setStyleSheet("color:#8B8492; font-size:11px; background:transparent;")
            layout.addWidget(title); layout.addWidget(text)
            item = QListWidgetItem(); item.setSizeHint(empty.sizeHint())
            self.list_widget.addItem(item); self.list_widget.setItemWidget(item, empty); return
        for warranty in warranties:
            order = get_service_order(warranty.service_order_id)
            folio = order.folio if order else f"#{warranty.service_order_id}"
            row = self._make_row(warranty, folio)
            item = QListWidgetItem(); item.setData(Qt.ItemDataRole.UserRole, warranty.id); item.setSizeHint(row.sizeHint())
            self.list_widget.addItem(item); self.list_widget.setItemWidget(item, row)
            self._row_items[row] = item

    def _make_row(self, warranty, folio):
        card = GlassCard(radius=18, shadow=True, tint="soft")
        card.installEventFilter(self)
        layout = QHBoxLayout(card); layout.setContentsMargins(18,14,14,14); layout.setSpacing(14)
        accent = QFrame(); accent.setFixedSize(5,46); accent.setStyleSheet("background:#8E6CCF; border-radius:2px;")
        info = QVBoxLayout(); info.setSpacing(3)
        top = QHBoxLayout(); top.setSpacing(8)
        folio_label = QLabel(folio); folio_label.setStyleSheet("color:#332B3B; font-size:14px; font-weight:750; background:transparent;")
        badge = QLabel("GARANTÍA"); badge.setStyleSheet("color:#6C4AB6; font-size:9px; font-weight:800; background:rgba(147,103,207,24); border:1px solid rgba(147,103,207,60); border-radius:7px; padding:3px 6px;")
        top.addWidget(folio_label); top.addWidget(badge); top.addStretch()
        meta = QLabel(f"{warranty.warranty_days} días  ·  Vence {self._format_date(warranty.expires_at)}")
        meta.setStyleSheet("color:#77707E; font-size:11px; background:transparent;")
        info.addLayout(top); info.addWidget(meta)
        open_button = GlassButton("Abrir", variant=GlassButton.OUTLINE)
        open_button.setFixedWidth(92); open_button.setFixedHeight(36); open_button.setToolTip("Abrir detalle de la garantía")
        open_button.clicked.connect(lambda checked=False, wid=warranty.id: self._open_warranty(wid))
        layout.addWidget(accent); layout.addLayout(info,1); layout.addWidget(open_button)
        return card

    def eventFilter(self, watched, event):
        if watched in self._row_items:
            item = self._row_items[watched]
            if event.type() == QEvent.Type.Enter:
                watched.set_tint("purple")
            elif event.type() == QEvent.Type.Leave:
                watched.set_tint("purple" if item is self.list_widget.currentItem() else "soft")
            elif event.type() == QEvent.Type.MouseButtonPress:
                self.list_widget.setCurrentItem(item)
                watched.set_tint("purple")
        return super().eventFilter(watched, event)

    def _sync_selected_rows(self):
        current = self.list_widget.currentItem()
        for row, item in self._row_items.items():
            row.set_tint("purple" if item is current else "soft")

    def _open_selected(self, item):
        warranty_id = item.data(Qt.ItemDataRole.UserRole)
        if warranty_id: self._open_warranty(warranty_id)

    def _open_warranty(self, warranty_id):
        WarrantyDetailDialog(warranty_id, self).exec()

    @staticmethod
    def _format_date(value):
        try: return datetime.fromisoformat(value).strftime("%d/%m/%Y")
        except (TypeError, ValueError): return "—"
