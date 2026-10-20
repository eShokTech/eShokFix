from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.services.permission_service import has_permission
from app.services.cash_cut_service import (
    create_cash_cut,
    get_cut_history,
    get_last_cut,
    get_open_cash_preview,
    get_pending_checkout_result,
    get_pending_technical_repairs,
    register_cash_movement,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog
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
        title.setStyleSheet(
            "color:#292631;font-size:27px;font-weight:750;background:transparent;"
        )
        subtitle = QLabel(
            "Controla ventas, efectivo, movimientos y resultado. "
            "El corte queda guardado como fotografía histórica."
        )
        subtitle.setStyleSheet(
            "color:#898391;font-size:12px;background:transparent;"
        )
        subtitle.setWordWrap(True)

        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box, 1)

        cash_in = GlassButton("Entrada", variant=GlassButton.OUTLINE)
        cash_in.setFixedWidth(105)
        cash_in.clicked.connect(lambda: self._register_manual_cash("INGRESO"))

        cash_out = GlassButton("Salida", variant=GlassButton.OUTLINE)
        cash_out.setFixedWidth(105)
        cash_out.clicked.connect(lambda: self._register_manual_cash("SALIDA"))

        cut = GlassButton("Realizar corte", variant=GlassButton.PRIMARY)
        cut.setMinimumWidth(145)
        cut.clicked.connect(self._create_cut)

        header.addWidget(cash_in)
        header.addWidget(cash_out)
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
        pending_title.setStyleSheet(
            "color:#2A2233;font-size:15px;font-weight:700;background:transparent;"
        )
        pending_hint = QLabel(
            "Estas reparaciones ya tienen cobro cerrado pero todavía no tienen cierre técnico."
        )
        pending_hint.setStyleSheet(
            "color:#82778F;font-size:11px;background:transparent;"
        )
        pending_layout.addWidget(pending_title)
        pending_layout.addWidget(pending_hint)

        self.pending_list = QListWidget()
        self.pending_list.setStyleSheet(
            "QListWidget { background:transparent; border:none; }"
            "QListWidget::item { background:transparent; border:none; padding:4px; }"
        )
        pending_layout.addWidget(self.pending_list)
        root.addWidget(pending_card, 1)

        history_card = GlassCard(radius=18, shadow=True, tint="soft")
        history_layout = QVBoxLayout(history_card)
        history_layout.setContentsMargins(18, 14, 18, 14)
        history_layout.setSpacing(8)

        history_title = QLabel("HISTORIAL DE CORTES")
        history_title.setStyleSheet(
            "color:#82778F;font-size:10px;font-weight:800;background:transparent;"
        )
        history_layout.addWidget(history_title)

        self.history_list = QListWidget()
        self.history_list.setMaximumHeight(150)
        self.history_list.setStyleSheet(
            "QListWidget { background:transparent; border:none; }"
            "QListWidget::item { background:transparent; border:none; padding:5px; }"
        )
        history_layout.addWidget(self.history_list)
        root.addWidget(history_card)

    def _ensure_action_permission(self, permission_key, action_label):
        if has_permission(self.user, permission_key):
            return True
        GlassMessageBox.warning(
            self, "Acción no permitida",
            f"Tu rol no tiene permiso para {action_label}. Solicita autorización al administrador.",
        )
        return False


    def refresh_data(self):
        self._refresh_summary()
        self._refresh_pending()
        self._refresh_history()

    def _refresh_summary(self):
        while self.summary_layout.count():
            item = self.summary_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        last = get_last_cut()
        title = QLabel("ÚLTIMO CORTE")
        title.setStyleSheet(
            "color:#82778F;font-size:10px;font-weight:800;background:transparent;"
        )
        self.summary_layout.addWidget(title)

        if last is None:
            text = QLabel(
                "Aún no se ha realizado ningún corte. "
                "Las entradas y ventas comenzarán a formar el primer periodo."
            )
            text.setStyleSheet(
                "color:#403849;font-size:13px;font-weight:700;background:transparent;"
            )
            text.setWordWrap(True)
            self.summary_layout.addWidget(text)
        else:
            row = QHBoxLayout()
            text = QLabel(
                "Corte #{} · {} · {} · Esperado {:,.2f} {} · Contado {:,.2f} {}"
                .format(
                    last["id"],
                    last["cut_type"],
                    last["ended_at"],
                    last["expected_cash"],
                    last["cash_currency_code"],
                    last["counted_cash"] or 0,
                    last["cash_currency_code"],
                )
            )
            text.setStyleSheet(
                "color:#403849;font-size:13px;font-weight:700;background:transparent;"
            )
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
            folio.setStyleSheet(
                "color:#332B3B;font-size:13px;font-weight:750;background:transparent;"
            )
            desc = QLabel(
                "{} · $ {:,.2f} {}".format(
                    repair["failure_description"] or "Reparación",
                    repair["price"],
                    repair["currency_code"],
                )
            )
            desc.setStyleSheet(
                "color:#77707E;font-size:11px;background:transparent;"
            )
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

    def _refresh_history(self):
        self.history_list.clear()
        history = get_cut_history(limit=12)

        if not history:
            item = QListWidgetItem("Todavía no hay cortes guardados.")
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsSelectable)
            self.history_list.addItem(item)
            return

        for cut in history:
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(6, 2, 6, 2)

            info = QVBoxLayout()
            title = QLabel(
                "Corte #{} · {}".format(cut["id"], cut["ended_at"] or "Sin fecha")
            )
            title.setStyleSheet(
                "color:#332B3B;font-size:12px;font-weight:750;background:transparent;"
            )
            detail = QLabel(
                "Esperado {:,.2f} {} · Contado {:,.2f} · Diferencia {:+,.2f}".format(
                    cut["expected_cash"],
                    cut["currency_code"],
                    cut["counted_cash"] or 0,
                    cut["difference"] or 0,
                )
            )
            detail.setStyleSheet(
                "color:#77707E;font-size:10px;background:transparent;"
            )
            info.addWidget(title)
            info.addWidget(detail)
            layout.addLayout(info, 1)

            view = GlassButton("Abrir", variant=GlassButton.GHOST)
            view.setFixedWidth(78)
            view.clicked.connect(
                lambda checked=False, cut_id=cut["id"]: self._open_cut_detail(cut_id)
            )
            layout.addWidget(view)

            item = QListWidgetItem()
            item.setSizeHint(row.sizeHint())
            self.history_list.addItem(item)
            self.history_list.setItemWidget(item, row)

    def _open_cut_detail(self, cut_id):
        if not self._ensure_action_permission("cash.cut.detail.view", "consultar el detalle de cortes anteriores"):
            return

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
        if not self._ensure_action_permission("cash.cut.close", "cerrar el corte de caja"):
            return

        try:
            preview = get_open_cash_preview()
            dialog = GlassDialog(parent=self, title="Cerrar corte")
            dialog.setMinimumSize(500, 340)
            dialog.resize(560, 390)

            layout = QVBoxLayout(dialog)
            layout.setContentsMargins(30, 26, 30, 26)
            layout.setSpacing(12)

            title = QLabel("CUADRE DE EFECTIVO")
            title.setStyleSheet(
                "color:#292631;font-size:18px;font-weight:800;background:transparent;"
            )
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)

            info = QLabel(
                "Antes de cerrar, cuenta físicamente el efectivo de la caja.\n\n"
                "Fondo inicial:  {:,.2f} {}\n"
                "Entradas:       {:,.2f} {}\n"
                "Salidas:        -{:,.2f} {}\n"
                "────────────────────────\n"
                "EFECTIVO ESPERADO: {:,.2f} {}"
                .format(
                    preview["opening_cash"], preview["currency_code"],
                    preview["cash_in"], preview["currency_code"],
                    preview["cash_out"], preview["currency_code"],
                    preview["expected_cash"], preview["currency_code"],
                )
            )
            info.setStyleSheet(
                "color:#5E5668;font-size:12px;background:transparent;"
            )
            info.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(title)
            layout.addWidget(info)

            count_title = QLabel("CONTEO FINAL DE CAJA")
            count_title.setStyleSheet(
                "color:#82778F;font-size:10px;font-weight:800;"
                "background:transparent;"
            )
            count_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(count_title)

            count_hint = QLabel(
                "Este es el dinero que realmente encontraste en el cajón. "
                "Cuéntalo físicamente y captura el total."
            )
            count_hint.setWordWrap(True)
            count_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            count_hint.setStyleSheet(
                "color:#756A85;font-size:11px;background:transparent;"
            )
            layout.addWidget(count_hint)

            counted = QDoubleSpinBox()
            counted.setDecimals(2)
            counted.setRange(0, 999999999)
            counted.setValue(preview["expected_cash"])
            counted.setPrefix("$ ")
            counted.setSuffix(f" {preview['currency_code']}")
            counted.setMinimumHeight(50)
            counted.setAlignment(Qt.AlignmentFlag.AlignCenter)
            counted.setStyleSheet(
                "QDoubleSpinBox { font-size:20px; font-weight:800; "
                "padding:6px 14px; border-radius:14px; "
                "border:1px solid rgba(108,74,182,75); "
                "background:rgba(255,255,255,185); color:#292532; }"
            )
            layout.addWidget(counted)

            difference_label = QLabel()
            difference_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            difference_label.setMinimumHeight(30)
            layout.addWidget(difference_label)

            def refresh_difference(value):
                difference = round(float(value) - float(preview["expected_cash"]), 2)
                if difference > 0:
                    text = f"SOBRANTE  +$ {difference:,.2f} {preview['currency_code']}"
                    style = (
                        "color:#39734A;background:#EAF5ED;border:1px solid #B9DEC3;"
                        "border-radius:10px;padding:6px;font-size:12px;font-weight:800;"
                    )
                elif difference < 0:
                    text = f"FALTANTE  -$ {abs(difference):,.2f} {preview['currency_code']}"
                    style = (
                        "color:#8A4D43;background:#F9ECE9;border:1px solid #E7C3BC;"
                        "border-radius:10px;padding:6px;font-size:12px;font-weight:800;"
                    )
                else:
                    text = f"CAJA CUADRADA  $ 0.00 {preview['currency_code']}"
                    style = (
                        "color:#39734A;background:#EAF5ED;border:1px solid #B9DEC3;"
                        "border-radius:10px;padding:6px;font-size:12px;font-weight:800;"
                    )
                difference_label.setText(text)
                difference_label.setStyleSheet(style)

            counted.valueChanged.connect(refresh_difference)
            refresh_difference(counted.value())

            hint = QLabel(
                "La diferencia se guarda como parte del corte. "
                "No modifica las ventas ni intenta 'arreglar' la caja."
            )
            hint.setWordWrap(True)
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hint.setStyleSheet(
                "color:#82778F;font-size:10px;background:transparent;"
            )
            layout.addWidget(hint)

            buttons = QHBoxLayout()
            cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
            accept = GlassButton("Cerrar corte", variant=GlassButton.PRIMARY)
            cancel.clicked.connect(dialog.reject)
            accept.clicked.connect(dialog.accept)
            buttons.addWidget(cancel)
            buttons.addStretch(1)
            buttons.addWidget(accept)
            layout.addLayout(buttons)

            if dialog.exec() != dialog.DialogCode.Accepted:
                return

            cut = create_cash_cut(
                created_by=(self.user or {}).get("id"),
                counted_cash=counted.value(),
            )
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo realizar el corte",
                str(exc),
            )
            return

        self.refresh_data()
        self._open_cut_detail(cut["id"])
        self.refresh_requested.emit()

    def _register_manual_cash(self, movement_type):
        if not self._ensure_action_permission("cash.movement.create", "registrar movimientos manuales de efectivo"):
            return

        title = "Entrada de efectivo" if movement_type == "INGRESO" else "Salida de efectivo"
        dialog = GlassDialog(parent=self, title=title)
        dialog.setMinimumSize(470, 300)
        dialog.resize(520, 340)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(30, 26, 30, 26)
        layout.setSpacing(12)

        heading = QLabel(title.upper())
        heading.setStyleSheet(
            "color:#292631;font-size:18px;font-weight:800;background:transparent;"
        )
        heading.setAlignment(Qt.AlignmentFlag.AlignCenter)

        amount = QDoubleSpinBox()
        amount.setDecimals(2)
        amount.setRange(0.01, 999999999)
        amount.setPrefix("$ ")
        amount.setSuffix(" MXN")
        amount.setMinimumHeight(42)

        reference = QLineEdit()
        reference.setPlaceholderText(
            "Motivo o descripción, por ejemplo: Fondo adicional"
        )

        hint = QLabel(
            "El movimiento se registrará como efectivo y quedará incluido "
            "en el próximo corte."
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(
            "color:#82778F;font-size:10px;background:transparent;"
        )
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)

        buttons = QHBoxLayout()
        cancel = GlassButton("Cancelar", variant=GlassButton.SECONDARY)
        save = GlassButton("Registrar", variant=GlassButton.PRIMARY)
        cancel.clicked.connect(dialog.reject)
        save.clicked.connect(dialog.accept)

        layout.addWidget(heading)
        layout.addWidget(amount)
        layout.addWidget(reference)
        layout.addWidget(hint)
        buttons.addWidget(cancel)
        buttons.addStretch(1)
        buttons.addWidget(save)
        layout.addLayout(buttons)

        if dialog.exec() != dialog.DialogCode.Accepted:
            return

        try:
            register_cash_movement(
                movement_type,
                amount.value(),
                reference.text(),
                created_by=(self.user or {}).get("id"),
            )
            self.refresh_data()
        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo registrar el movimiento",
                str(exc),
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
