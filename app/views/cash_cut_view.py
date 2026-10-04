from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QVBoxLayout, QWidget

from app.services.cash_cut_service import (
    create_cash_cut,
    get_last_cut,
    get_pending_checkout_result,
    get_pending_technical_repairs,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_message_box import GlassMessageBox
from app.views.cash_cut_detail_view import CashCutDetailDialog
from app.views.repair_technical_pos_view import RepairTechnicalPOSDialog


class CashCutView(QWidget):
    refresh_requested = Signal()

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or getattr(parent, "user", None) or {}
        self._build_ui()
        self.refresh_data()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(14)

        header = QHBoxLayout()
        title_box = QVBoxLayout()
        title_box.setSpacing(3)
        title = QLabel("Cortes y caja")
        title.setStyleSheet("color:#292631;font-size:27px;font-weight:750;background:transparent;")
        subtitle = QLabel(
            "El negocio decide cuándo cortar. Cada movimiento queda ligado a un solo corte."
        )
        subtitle.setStyleSheet("color:#898391;font-size:12px;background:transparent;")
        subtitle.setWordWrap(True)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        cut = GlassButton("Realizar corte", variant=GlassButton.PRIMARY)
        cut.setMinimumWidth(145)
        cut.clicked.connect(self._create_cut)
        header.addWidget(cut)
        root.addLayout(header)

        self.summary_card = GlassCard(radius=18, shadow=True, tint="soft")
        self.summary_layout = QVBoxLayout(self.summary_card)
        self.summary_layout.setContentsMargins(18, 14, 18, 14)
        root.addWidget(self.summary_card)

        pending_card = GlassCard(radius=18, shadow=True, tint="purple")
        pending_layout = QVBoxLayout(pending_card)
        pending_layout.setContentsMargins(18, 14, 18, 14)
        pending_layout.setSpacing(8)

        pending_title = QLabel("POS TÉCNICO PENDIENTE")
        pending_title.setStyleSheet("color:#2A2233;font-size:15px;font-weight:700;background:transparent;")
        pending_hint = QLabel(
            "Estas reparaciones ya tienen cobro cerrado pero todavía no tienen cierre técnico."
        )
        pending_hint.setStyleSheet("color:#82778F;font-size:11px;background:transparent;")
        pending_layout.addWidget(pending_title)
        pending_layout.addWidget(pending_hint)

        self.pending_list = QListWidget()
        self.pending_list.setStyleSheet(
            "QListWidget { background:transparent; border:none; }"
            "QListWidget::item { background:transparent; border:none; padding:4px; }"
        )
        pending_layout.addWidget(self.pending_list)
        root.addWidget(pending_card, 1)

    def refresh_data(self):
        self._refresh_summary()
        self._refresh_pending()

    def _refresh_summary(self):
        while self.summary_layout.count():
            item = self.summary_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        last = get_last_cut()
        title = QLabel("ÚLTIMO CORTE")
        title.setStyleSheet("color:#82778F;font-size:10px;font-weight:800;background:transparent;")
        self.summary_layout.addWidget(title)

        if last is None:
            text = QLabel("Aún no se ha realizado ningún corte.")
            text.setStyleSheet("color:#403849;font-size:13px;font-weight:700;background:transparent;")
            self.summary_layout.addWidget(text)
        else:
            row = QHBoxLayout()
            text = QLabel(
                "Corte #{} · {} · {}"
                .format(last["id"], last["cut_type"], last["ended_at"])
            )
            text.setStyleSheet("color:#403849;font-size:13px;font-weight:700;background:transparent;")
            row.addWidget(text, 1)
            view = GlassButton("Ver corte", variant=GlassButton.OUTLINE)
            view.setFixedWidth(105)
            view.clicked.connect(
                lambda _=False, cut_id=last["id"]: self._open_cut_detail(cut_id)
            )
            row.addWidget(view)
            self.summary_layout.addLayout(row)

    def _refresh_pending(self):
        self.pending_list.clear()
        pending = get_pending_technical_repairs()
        if not pending:
            item = QListWidgetItem("No hay POS Técnico pendientes.")
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            self.pending_list.addItem(item)
            return

        for repair in pending:
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(6, 4, 6, 4)
            info = QVBoxLayout()
            folio = QLabel(repair["folio"])
            folio.setStyleSheet("color:#332B3B;font-size:13px;font-weight:750;background:transparent;")
            desc = QLabel(
                "{} · $ {:,.2f} {}".format(
                    repair["failure_description"] or "Reparación",
                    repair["price"],
                    repair["currency_code"],
                )
            )
            desc.setStyleSheet("color:#77707E;font-size:11px;background:transparent;")
            info.addWidget(folio)
            info.addWidget(desc)
            layout.addLayout(info, 1)

            open_button = GlassButton("Resolver", variant=GlassButton.OUTLINE)
            open_button.setFixedWidth(95)
            open_button.clicked.connect(
                lambda checked=False, oid=repair["id"]: self._open_pending(oid)
            )
            layout.addWidget(open_button)

            item = QListWidgetItem()
            item.setSizeHint(row.sizeHint())
            self.pending_list.addItem(item)
            self.pending_list.setItemWidget(item, row)

    def _open_cut_detail(self, cut_id):
        try:
            detail = CashCutDetailDialog(cut_id, self)
            detail.exec()
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo abrir el corte",
                str(exc),
            )

    def _create_cut(self):
        try:
            cut = create_cash_cut(
                created_by=(self.user or {}).get("id"),
            )
        except Exception as exc:
            GlassMessageBox.critical(self, "No se pudo realizar el corte", str(exc))
            return

        self.refresh_data()

        try:
            detail = CashCutDetailDialog(cut["id"], self)
            detail.exec()
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "Corte realizado",
                "El corte fue guardado correctamente, pero no se pudo abrir "
                f"su detalle.\n\n{exc}",
            )

    def _open_pending(self, order_id):
        try:
            checkout = get_pending_checkout_result(order_id)
            if checkout is None:
                raise ValueError(
                    "No se encontró el cobro cerrado necesario para abrir el POS Técnico."
                )
            dialog = RepairTechnicalPOSDialog(
                order_id,
                checkout,
                self.window(),
                user=self.user,
            )
            dialog.exec()
            self.refresh_data()
            self.refresh_requested.emit()
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo abrir el POS Técnico",
                str(exc),
            )
