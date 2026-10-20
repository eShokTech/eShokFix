            button.setEnabled(has_permission(self.user, "settings.repair_catalog.manage"))
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QSizePolicy,
    QWidget,
)

from app.models.repair_type import RepairType, RepairTypeVariant
from app.services.permission_service import has_permission
from app.services.repair_type_service import (
    activate_repair_type,
    deactivate_repair_type,
    get_repair_type,
    get_repair_types,
    save_repair_type,
    save_repair_variant,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.glass_message_box import GlassMessageBox
from app.ui.components.glass_input import GlassInput


class RepairTypeDialog(GlassDialog):
    def __init__(self, repair=None, parent=None):
        super().__init__(parent, "Reparación")
        self.repair = repair
        self.setWindowTitle("Reparación")
        self.setMinimumSize(520, 420)
        self.resize(560, 470)

        root = QVBoxLayout(self)
        self.setStyleSheet("""
            QSpinBox {
                background: rgba(255,255,255,205);
                color: #403849;
                border: 1px solid rgba(181,151,211,105);
                border-radius: 12px;
                padding: 8px 12px;
                min-height: 24px;
            }
            QSpinBox:hover {
                border: 1px solid rgba(174,136,211,145);
            }
            QTextEdit {
                background: rgba(255,255,255,205);
                color: #403849;
                border: 1px solid rgba(181,151,211,105);
                border-radius: 12px;
                padding: 8px 12px;
                min-height: 78px;
            }
            QTextEdit:focus {
                border: 1px solid rgba(174,136,211,185);
            }
            QCheckBox {
                color: #625a69;
                spacing: 8px;
                background: transparent;
            }
            QCheckBox::indicator {
                width: 19px;
                height: 19px;
                border-radius: 6px;
                border: 1px solid rgba(181,151,211,125);
                background: rgba(255,255,255,190);
            }
            QCheckBox::indicator:hover {
                border: 1px solid rgba(174,136,211,185);
                background: rgba(245,239,250,220);
            }
            QCheckBox::indicator:checked {
                border: 1px solid rgba(137,91,181,190);
                background: rgba(147,103,207,145);
            }
        """)
        root.setContentsMargins(36, 34, 36, 30)
        root.setSpacing(14)

        title = QLabel("Reparación")
        title.setStyleSheet("color:#292631; font-size:22px; font-weight:700; background:transparent;")
        root.addWidget(title)

        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(10)

        self.name = GlassInput()
        self.name.setText(repair.name if repair else "")
        self.code = GlassInput()
        self.code.setText(repair.code if repair else "")
        self.days = QSpinBox()
        self.days.setRange(0, 3650)
        self.days.setValue(repair.warranty_days if repair else 0)
        self.applies = QCheckBox("Aplica garantía")
        self.applies.setChecked(repair.applies_warranty if repair else True)
        self.variants = QCheckBox("Tiene variantes")
        self.variants.setChecked(repair.has_variants if repair else False)
        self.conditions = QTextEdit()
        self.conditions.setPlainText(repair.warranty_conditions if repair else "")
        self.conditions.setPlaceholderText("Qué cubre y qué no cubre esta garantía.")
        self.notes = GlassInput()
        self.notes.setText(repair.notes if repair else "")

        for label, widget in (
            ("Nombre", self.name),
            ("Código", self.code),
            ("Garantía (días)", self.days),
            ("", self.applies),
            ("", self.variants),
            ("Condiciones de garantía", self.conditions),
            ("Notas", self.notes),
        ):
            form.addRow(label, widget)

        root.addLayout(form)
        root.addStretch(1)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = GlassButton("Cancelar", variant=GlassButton.GHOST)
        save = GlassButton("Guardar", variant=GlassButton.PRIMARY)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        root.addLayout(buttons)

    def value(self):
        return RepairType(
            id=self.repair.id if self.repair else None,
            code=self.code.text(),
            name=self.name.text(),
            has_variants=self.variants.isChecked(),
            warranty_days=self.days.value(),
            applies_warranty=self.applies.isChecked(),
            active=self.repair.active if self.repair else True,
            warranty_conditions=self.conditions.toPlainText(),
            notes=self.notes.text(),
        )


class VariantDialog(GlassDialog):
    def __init__(self, repair_type_id, variant=None, parent=None):
        super().__init__(parent, "Variante de reparación")
        self.variant = variant
        self.repair_type_id = repair_type_id
        self.setWindowTitle("Variante de reparación")
        self.setMinimumSize(500, 380)
        self.resize(540, 430)

        root = QVBoxLayout(self)
        self.setStyleSheet("""
            QSpinBox {
                background: rgba(255,255,255,205);
                color: #403849;
                border: 1px solid rgba(181,151,211,105);
                border-radius: 12px;
                padding: 8px 12px;
                min-height: 24px;
            }
            QSpinBox:hover {
                border: 1px solid rgba(174,136,211,145);
            }
            QTextEdit {
                background: rgba(255,255,255,205);
                color: #403849;
                border: 1px solid rgba(181,151,211,105);
                border-radius: 12px;
                padding: 8px 12px;
                min-height: 78px;
            }
            QTextEdit:focus {
                border: 1px solid rgba(174,136,211,185);
            }
            QCheckBox {
                color: #625a69;
                spacing: 8px;
                background: transparent;
            }
            QCheckBox::indicator {
                width: 19px;
                height: 19px;
                border-radius: 6px;
                border: 1px solid rgba(181,151,211,125);
                background: rgba(255,255,255,190);
            }
            QCheckBox::indicator:hover {
                border: 1px solid rgba(174,136,211,185);
                background: rgba(245,239,250,220);
            }
            QCheckBox::indicator:checked {
                border: 1px solid rgba(137,91,181,190);
                background: rgba(147,103,207,145);
            }
        """)
        root.setContentsMargins(36, 34, 36, 30)
        root.setSpacing(14)

        title = QLabel("Variante de reparación")
        title.setStyleSheet("color:#292631; font-size:22px; font-weight:700; background:transparent;")
        root.addWidget(title)

        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(10)

        self.name = GlassInput()
        self.name.setText(variant.name if variant else "")
        self.code = GlassInput()
        self.code.setText(variant.code if variant else "")
        self.days = QSpinBox()
        self.days.setRange(0, 3650)
        self.days.setValue(variant.warranty_days if variant else 0)
        self.applies = QCheckBox("Aplica garantía")
        self.applies.setChecked(variant.applies_warranty if variant else True)
        self.active = QCheckBox("Activa")
        self.active.setChecked(variant.active if variant else True)
        self.conditions = QTextEdit()
        self.conditions.setPlainText(variant.warranty_conditions if variant else "")
        self.conditions.setPlaceholderText("Qué cubre y qué no cubre esta garantía.")
        self.notes = GlassInput()
        self.notes.setText(variant.notes if variant else "")

        for label, widget in (
            ("Nombre", self.name),
            ("Código", self.code),
            ("Garantía (días)", self.days),
            ("", self.applies),
            ("", self.active),
            ("Condiciones de garantía", self.conditions),
            ("Notas", self.notes),
        ):
            form.addRow(label, widget)

        root.addLayout(form)
        root.addStretch(1)

        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = GlassButton("Cancelar", variant=GlassButton.GHOST)
        save = GlassButton("Guardar", variant=GlassButton.PRIMARY)
        cancel.clicked.connect(self.reject)
        save.clicked.connect(self.accept)
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        root.addLayout(buttons)

    def value(self):
        return RepairTypeVariant(
            id=self.variant.id if self.variant else None,
            repair_type_id=self.repair_type_id,
            code=self.code.text(),
            name=self.name.text(),
            warranty_days=self.days.value(),
            applies_warranty=self.applies.isChecked(),
            active=self.active.isChecked(),
            warranty_conditions=self.conditions.toPlainText(),
            notes=self.notes.text(),
        )


class RepairCatalogView(QWidget):
    back_requested = Signal()

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or getattr(parent, "user", None) or {}
        self.setObjectName("repairCatalogView")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._build_ui()
        self.load()

    def _build_ui(self):
        root = QVBoxLayout(self)
        self.setStyleSheet("""
            QSpinBox {
                background: rgba(255,255,255,205);
                color: #403849;
                border: 1px solid rgba(181,151,211,105);
                border-radius: 12px;
                padding: 8px 12px;
                min-height: 24px;
            }
            QSpinBox:hover {
                border: 1px solid rgba(174,136,211,145);
            }
            QCheckBox {
                color: #625a69;
                spacing: 8px;
                background: transparent;
            }
            QCheckBox::indicator {
                width: 19px;
                height: 19px;
                border-radius: 6px;
                border: 1px solid rgba(181,151,211,125);
                background: rgba(255,255,255,190);
            }
            QCheckBox::indicator:hover {
                border: 1px solid rgba(174,136,211,185);
                background: rgba(245,239,250,220);
            }
            QCheckBox::indicator:checked {
                border: 1px solid rgba(137,91,181,190);
                background: rgba(147,103,207,145);
            }
        """)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(14)

        header = QHBoxLayout()
        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(125)
        back.clicked.connect(self.back_requested.emit)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        title = QLabel("Catálogo de reparaciones")
        title.setStyleSheet("color:#292631; font-size:26px; font-weight:700; background:transparent;")
        subtitle = QLabel(
            "Cada reparación define únicamente si tiene garantía y cuántos días. "
            "Las variantes permiten casos como Tipo C, V8, pieza completa y pin de carga."
        )
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color:#898391; font-size:13px; background:transparent;")
        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        header.addWidget(back)
        header.addSpacing(12)
        header.addLayout(title_box, 1)
        root.addLayout(header)

        card = GlassCard(radius=24, shadow=True, tint="soft")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(22, 20, 22, 20)
        card_layout.setSpacing(14)

        section = QLabel("REPARACIONES")
        section.setStyleSheet("color:#5f5869; font-size:12px; font-weight:700; letter-spacing:1px; background:transparent;")
        card_layout.addWidget(section)

        # Catálogo visual GlassUI. No usamos QTableWidget aquí:
        # cada reparación es una fila visual compuesta por tarjetas y
        # etiquetas, evitando el viewport/clipping propio de QTableView.
        self.catalog_list = QVBoxLayout()
        self.catalog_list.setSpacing(8)

        self.catalog_header = QHBoxLayout()
        self.catalog_header.setContentsMargins(14, 0, 14, 0)
        self.catalog_header.setSpacing(12)
        for text, stretch in (
            ("REPARACIÓN", 4),
            ("GARANTÍA", 1),
            ("DÍAS", 1),
            ("VARIANTES", 1),
            ("ESTADO", 1),
        ):
            label = QLabel(text)
            label.setStyleSheet(
                "color:#7b7287; font-size:10px; font-weight:700; "
                "letter-spacing:1px; background:transparent;"
            )
            self.catalog_header.addWidget(label, stretch)
        card_layout.addLayout(self.catalog_header)
        card_layout.addLayout(self.catalog_list, 1)

        self._catalog_rows = []

        buttons = QHBoxLayout()
        for text, slot in (
            ("Nueva", self.add_repair),
            ("Editar", self.edit_repair),
            ("Variantes", self.manage_variants),
        ):
            button = GlassButton(text, variant=GlassButton.SECONDARY)
            button.setFixedWidth(112)
            button.clicked.connect(slot)
            buttons.addWidget(button)

        self.status_button = GlassButton("Desactivar", variant=GlassButton.SECONDARY)
        self.status_button.setFixedWidth(112)
        self.status_button.setEnabled(has_permission(self.user, "settings.repair_catalog.manage"))
        self.status_button.clicked.connect(self.toggle_active)
        buttons.addWidget(self.status_button)
        buttons.addStretch()
        card_layout.addLayout(buttons)

        root.addWidget(card, 1)

    def load(self):
        self.items = get_repair_types()

        while self.catalog_list.count():
            item = self.catalog_list.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        self._catalog_rows = []

        for repair in self.items:
            row = GlassCard(radius=16, shadow=False, tint="clear")
            row.setObjectName("repairCatalogRow")
            row.setCursor(Qt.CursorShape.PointingHandCursor)

            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(14, 10, 14, 10)
            row_layout.setSpacing(12)

            name = QLabel(repair.name)
            name.setStyleSheet(
                "color:#403849; font-size:12px; font-weight:700; "
                "background:transparent;"
            )
            name.setWordWrap(True)

            warranty = QLabel("Sí" if repair.applies_warranty else "No")
            warranty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            warranty.setStyleSheet(
                "color:#6e5a82; font-size:11px; font-weight:600; "
                "background:rgba(147,103,207,28); border-radius:10px; "
                "padding:5px 10px;"
            )

            days = QLabel(str(repair.warranty_days))
            days.setAlignment(Qt.AlignmentFlag.AlignCenter)
            days.setStyleSheet(
                "color:#51495a; font-size:11px; font-weight:650; background:transparent;"
            )

            variants = QLabel("Sí" if repair.has_variants else "No")
            variants.setAlignment(Qt.AlignmentFlag.AlignCenter)
            variants.setStyleSheet(
                "color:#625a69; font-size:11px; background:transparent;"
            )

            status = QLabel("ACTIVA" if repair.active else "INACTIVA")
            status.setAlignment(Qt.AlignmentFlag.AlignCenter)
            if repair.active:
                status.setStyleSheet(
                    "color:#285a3c; font-size:11px; font-weight:800; "
                    "background:rgba(120,190,150,82); border:1px solid "
                    "rgba(82,145,110,150); border-radius:10px; padding:5px 10px;"
                )
            else:
                status.setStyleSheet(
                    "color:#6f5961; font-size:11px; font-weight:800; "
                    "background:rgba(220,205,210,92); border:1px solid "
                    "rgba(168,145,153,145); border-radius:10px; padding:5px 10px;"
                )

            row_layout.addWidget(name, 4)
            row_layout.addWidget(warranty, 1)
            row_layout.addWidget(days, 1)
            row_layout.addWidget(variants, 1)
            row_layout.addWidget(status, 1)

            row.mousePressEvent = lambda event, r=repair: self._select_visual_row(r)
            self.catalog_list.addWidget(row)
            self._catalog_rows.append((row, repair))

        self.catalog_list.addStretch(1)
        self._selected_repair_id = None
        self._refresh_visual_selection()
        self._refresh_status_button()

    def _select_visual_row(self, repair):
        self._selected_repair_id = repair.id
        self._refresh_visual_selection()
        self._refresh_status_button()

    def _refresh_status_button(self):
        repair = self.selected()
        if repair is None:
            self.status_button.setText("Desactivar")
            self.status_button.setEnabled(False)
            return
        self.status_button.setEnabled(True)
        self.status_button.setText("Desactivar" if repair.active else "Activar")

    def _refresh_visual_selection(self):
        selected_id = getattr(self, "_selected_repair_id", None)
        for row, repair in getattr(self, "_catalog_rows", []):
            if repair.id == selected_id:
                row.set_tint("purple")
            else:
                row.set_tint("clear")

    def selected(self):
        repair_id = getattr(self, "_selected_repair_id", None)
        if repair_id is None:
            return None
        return get_repair_type(repair_id)

    def add_repair(self):
        if not has_permission(self.user, "settings.repair_catalog.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar el catálogo de reparaciones.")
            return

        dialog = RepairTypeDialog(parent=self.window())
        if dialog.exec() != RepairTypeDialog.DialogCode.Accepted:
            return

        try:
            save_repair_type(dialog.value())
            self.load()
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar", str(exc))

    def edit_repair(self):
        if not has_permission(self.user, "settings.repair_catalog.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar el catálogo de reparaciones.")
            return

        repair = self.selected()
        if not repair:
            return

        dialog = RepairTypeDialog(repair, self.window())
        if dialog.exec() != RepairTypeDialog.DialogCode.Accepted:
            return

        try:
            save_repair_type(dialog.value())
            self.load()
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar", str(exc))

    def toggle_active(self):
        if not has_permission(self.user, "settings.repair_catalog.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar el catálogo de reparaciones.")
            return

        repair = self.selected()
        if not repair:
            return

        activating = not repair.active
        title = "Activar reparación" if activating else "Desactivar reparación"
        action = "Activar" if activating else "Desactivar"
        message = (
            f"¿{action} {repair.name}?\n"
            + ("Las variantes volverán a estar disponibles." if activating else "Las variantes también quedarán inactivas. Los registros históricos no se eliminan.")
        )
        result = GlassMessageBox.question(
            self,
            title,
            message,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if result != QMessageBox.StandardButton.Yes:
            return

        try:
            if activating:
                activate_repair_type(repair.id)
            else:
                deactivate_repair_type(repair.id)
            self.load()
        except Exception as exc:
            GlassMessageBox.warning(self, f"No se pudo {action.lower()}", str(exc))

    def manage_variants(self):
        if not has_permission(self.user, "settings.repair_catalog.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar el catálogo de reparaciones.")
            return

        repair = self.selected()
        if not repair:
            return

        if not repair.has_variants:
            GlassMessageBox.information(
                self,
                "Sin variantes",
                "Esta reparación no está configurada para usar variantes.",
            )
            return

        dialog = VariantManagerDialog(repair, self.window())

        # No usamos exec() aquí. El event loop anidado de QDialog puede
        # dejar la página Glass con una geometría de viewport stale al
        # regresar. open() mantiene la ventana modal sin bloquear el loop
        # principal y finished nos permite restaurar la vista al cerrarse.
        dialog.finished.connect(self._on_variant_dialog_finished)
        self._variant_dialog = dialog
        dialog.open()

    def _on_variant_dialog_finished(self, _result):
        self._variant_dialog = None
        self.load()

        stack = self.parentWidget()
        if stack is not None:
            stack_layout = stack.layout()
            if stack_layout is not None:
                stack_layout.activate()
            stack.update()

        self.updateGeometry()
        self.update()


class VariantManagerDialog(GlassDialog):
    def __init__(self, repair, parent=None):
        super().__init__(parent, f"Variantes · {repair.name}")
        self.repair = repair
        self.setWindowTitle(f"Variantes · {repair.name}")
        self.setMinimumSize(620, 420)
        self.resize(680, 470)

        root = QVBoxLayout(self)
        self.setStyleSheet("""
            QSpinBox {
                background: rgba(255,255,255,205);
                color: #403849;
                border: 1px solid rgba(181,151,211,105);
                border-radius: 12px;
                padding: 8px 12px;
                min-height: 24px;
            }
            QSpinBox:hover {
                border: 1px solid rgba(174,136,211,145);
            }
            QCheckBox {
                color: #625a69;
                spacing: 8px;
                background: transparent;
            }
            QCheckBox::indicator {
                width: 19px;
                height: 19px;
                border-radius: 6px;
                border: 1px solid rgba(181,151,211,125);
                background: rgba(255,255,255,190);
            }
            QCheckBox::indicator:hover {
                border: 1px solid rgba(174,136,211,185);
                background: rgba(245,239,250,220);
            }
            QCheckBox::indicator:checked {
                border: 1px solid rgba(137,91,181,190);
                background: rgba(147,103,207,145);
            }
        """)
        root.setContentsMargins(36, 34, 36, 30)
        root.setSpacing(14)

        title = QLabel(f"Variantes · {repair.name}")
        title.setStyleSheet("color:#292631; font-size:22px; font-weight:700; background:transparent;")
        root.addWidget(title)

        card = GlassCard(radius=20, shadow=False, tint="clear")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)

        self.variant_list = QVBoxLayout()
        self.variant_list.setSpacing(8)
        self.variant_rows = []
        card_layout.addLayout(self.variant_list)
        root.addWidget(card, 1)

        row = QHBoxLayout()
        new_button = GlassButton("Nueva", variant=GlassButton.SECONDARY)
        edit_button = GlassButton("Editar", variant=GlassButton.SECONDARY)
        close_button = GlassButton("Cerrar", variant=GlassButton.GHOST)
        new_button.clicked.connect(self.add)
        edit_button.clicked.connect(self.edit)
        close_button.clicked.connect(self.accept)
        row.addWidget(new_button)
        row.addWidget(edit_button)
        row.addStretch()
        row.addWidget(close_button)
        root.addLayout(row)

        self.load()

    def load(self):
        self.repair = get_repair_type(self.repair.id)
        while self.variant_list.count():
            item = self.variant_list.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.variant_rows = []

        for variant in self.repair.variants:
            row = GlassCard(radius=14, shadow=False, tint="clear")
            layout = QHBoxLayout(row)
            layout.setContentsMargins(14, 10, 14, 10)
            name = QLabel(variant.name)
            name.setStyleSheet("color:#403849; font-size:12px; font-weight:650; background:transparent;")
            detail = QLabel(
                f"{'Con garantía' if variant.applies_warranty else 'Sin garantía'} · "
                f"{variant.warranty_days} días"
            )
            detail.setStyleSheet("color:#62596c; font-size:11px; font-weight:650; background:transparent;")
            status = QLabel("ACTIVA" if variant.active else "INACTIVA")
            if variant.active:
                status.setStyleSheet(
                    "color:#285a3c; font-size:10px; font-weight:800; "
                    "background:rgba(120,190,150,82); border:1px solid "
                    "rgba(82,145,110,150); border-radius:10px; padding:5px 9px;"
                )
            else:
                status.setStyleSheet(
                    "color:#6f5961; font-size:10px; font-weight:800; "
                    "background:rgba(220,205,210,92); border:1px solid "
                    "rgba(168,145,153,145); border-radius:10px; padding:5px 9px;"
                )
            layout.addWidget(name, 2)
            layout.addWidget(detail, 2)
            layout.addWidget(status, 0, Qt.AlignmentFlag.AlignRight)
            row.mousePressEvent = lambda event, v=variant: self._select_variant(v)
            self.variant_list.addWidget(row)
            self.variant_rows.append((row, variant))
        self.variant_list.addStretch(1)
        self._selected_variant_id = None

    def _select_variant(self, variant):
        self._selected_variant_id = variant.id
        for row, item in self.variant_rows:
            row.set_tint("purple" if item.id == variant.id else "clear")

    def selected(self):
        variant_id = getattr(self, "_selected_variant_id", None)
        if variant_id is None:
            return None
        return next((v for v in self.repair.variants if v.id == variant_id), None)

    def add(self):
        dialog = VariantDialog(self.repair.id, parent=self)
        if dialog.exec() != VariantDialog.DialogCode.Accepted:
            return

        try:
            save_repair_variant(dialog.value())
            self.load()
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar", str(exc))

    def edit(self):
        variant = self.selected()
        if not variant:
            return

        dialog = VariantDialog(self.repair.id, variant, self)
        if dialog.exec() != VariantDialog.DialogCode.Accepted:
            return

        try:
            save_repair_variant(dialog.value())
            self.load()
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar", str(exc))
