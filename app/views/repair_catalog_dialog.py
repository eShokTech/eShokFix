from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.models.repair_type import RepairType, RepairTypeVariant
from app.services.repair_type_service import (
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


class RepairTypeDialog(GlassDialog):
    def __init__(self, repair=None, parent=None):
        super().__init__(parent, "Reparación")
        self.repair = repair
        self.setWindowTitle("Reparación")
        self.setMinimumSize(520, 420)
        self.resize(560, 470)

        root = QVBoxLayout(self)
        root.setContentsMargins(36, 34, 36, 30)
        root.setSpacing(14)

        title = QLabel("Reparación")
        title.setStyleSheet("color:#292631; font-size:22px; font-weight:700; background:transparent;")
        root.addWidget(title)

        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(10)

        self.name = QLineEdit(repair.name if repair else "")
        self.code = QLineEdit(repair.code if repair else "")
        self.days = QSpinBox()
        self.days.setRange(0, 3650)
        self.days.setValue(repair.warranty_days if repair else 0)
        self.applies = QCheckBox("Aplica garantía")
        self.applies.setChecked(repair.applies_warranty if repair else True)
        self.variants = QCheckBox("Tiene variantes")
        self.variants.setChecked(repair.has_variants if repair else False)
        self.active = QCheckBox("Activa")
        self.active.setChecked(repair.active if repair else True)
        self.notes = QLineEdit(repair.notes if repair else "")

        for label, widget in (
            ("Nombre", self.name),
            ("Código", self.code),
            ("Garantía (días)", self.days),
            ("", self.applies),
            ("", self.variants),
            ("", self.active),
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
            active=self.active.isChecked(),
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
        root.setContentsMargins(36, 34, 36, 30)
        root.setSpacing(14)

        title = QLabel("Variante de reparación")
        title.setStyleSheet("color:#292631; font-size:22px; font-weight:700; background:transparent;")
        root.addWidget(title)

        form = QFormLayout()
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(10)

        self.name = QLineEdit(variant.name if variant else "")
        self.code = QLineEdit(variant.code if variant else "")
        self.days = QSpinBox()
        self.days.setRange(0, 3650)
        self.days.setValue(variant.warranty_days if variant else 0)
        self.applies = QCheckBox("Aplica garantía")
        self.applies.setChecked(variant.applies_warranty if variant else True)
        self.active = QCheckBox("Activa")
        self.active.setChecked(variant.active if variant else True)
        self.notes = QLineEdit(variant.notes if variant else "")

        for label, widget in (
            ("Nombre", self.name),
            ("Código", self.code),
            ("Garantía (días)", self.days),
            ("", self.applies),
            ("", self.active),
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
            notes=self.notes.text(),
        )


class RepairCatalogView(QWidget):
    back_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("repairCatalogView")
        self.setMinimumHeight(420)
        self._build_ui()
        self.load()

    def _build_ui(self):
        root = QVBoxLayout(self)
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

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["Reparación", "Garantía", "Días", "Variantes", "Estado"]
        )
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(False)
        self.table.setStyleSheet(
            """
            QTableWidget {
                background: rgba(255,255,255,92);
                border: 1px solid rgba(255,255,255,150);
                border-radius: 16px;
                color: #403849;
                gridline-color: rgba(170,150,190,45);
                selection-background-color: rgba(147,103,207,55);
                selection-color: #3d2c4c;
                padding: 6px;
            }
            QHeaderView::section {
                background: rgba(247,243,251,175);
                color: #6d6477;
                border: none;
                padding: 9px 7px;
                font-weight: 700;
            }
            """
        )
        card_layout.addWidget(self.table, 1)

        buttons = QHBoxLayout()
        for text, slot in (
            ("Nueva", self.add_repair),
            ("Editar", self.edit_repair),
            ("Variantes", self.manage_variants),
            ("Desactivar", self.deactivate),
        ):
            button = GlassButton(text, variant=GlassButton.SECONDARY)
            button.setFixedWidth(112)
            button.clicked.connect(slot)
            buttons.addWidget(button)
        buttons.addStretch()
        card_layout.addLayout(buttons)

        root.addWidget(card, 1)

    def load(self):
        self.items = get_repair_types()
        self.table.setRowCount(0)

        for repair in self.items:
            row = self.table.rowCount()
            self.table.insertRow(row)

            values = [
                repair.name,
                "Sí" if repair.applies_warranty else "No",
                str(repair.warranty_days),
                "Sí" if repair.has_variants else "No",
                "Activa" if repair.active else "Inactiva",
            ]

            for col, value in enumerate(values):
                self.table.setItem(row, col, QTableWidgetItem(value))

            self.table.item(row, 0).setData(Qt.ItemDataRole.UserRole, repair.id)

        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)

    def selected(self):
        row = self.table.currentRow()
        if row < 0:
            return None

        repair_id = self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)
        return get_repair_type(repair_id)

    def add_repair(self):
        dialog = RepairTypeDialog(parent=self)
        if dialog.exec() != RepairTypeDialog.DialogCode.Accepted:
            return

        try:
            save_repair_type(dialog.value())
            self.load()
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar", str(exc))

    def edit_repair(self):
        repair = self.selected()
        if not repair:
            return

        dialog = RepairTypeDialog(repair, self)
        if dialog.exec() != RepairTypeDialog.DialogCode.Accepted:
            return

        try:
            save_repair_type(dialog.value())
            self.load()
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo guardar", str(exc))

    def deactivate(self):
        repair = self.selected()
        if not repair:
            return

        result = GlassMessageBox.question(
            self,
            "Desactivar reparación",
            f"¿Desactivar {repair.name}?\nLos registros históricos no se eliminan.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if result != QMessageBox.StandardButton.Yes:
            return

        try:
            deactivate_repair_type(repair.id)
            self.load()
        except Exception as exc:
            GlassMessageBox.warning(self, "No se pudo desactivar", str(exc))

    def manage_variants(self):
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

        dialog = VariantManagerDialog(repair, self)

        # No usamos exec() aquí. El event loop anidado de QDialog puede
        # dejar la página Glass con una geometría de viewport stale al
        # regresar. open() mantiene la ventana modal sin bloquear el loop
        # principal y finished nos permite restaurar la vista al cerrarse.
        dialog.finished.connect(self._on_variant_dialog_finished)
        self._variant_dialog = dialog
        dialog.open()

    def _on_variant_dialog_finished(self, _result):
        dialog = self.sender()
        if dialog is not None:
            dialog.deleteLater()

        self._variant_dialog = None
        QTimer.singleShot(0, self._restore_after_variant_dialog)
        QTimer.singleShot(60, self._restore_after_variant_dialog)

    def _restore_after_variant_dialog(self):
        self.load()

        # La página vive directamente dentro de QStackedWidget. Reaplicamos
        # su geometría actual para que el cierre del GlassDialog no deje el
        # viewport con la altura anterior.
        stack = self.parentWidget()
        if stack is not None:
            stack_layout = stack.layout()
            if stack_layout is not None:
                stack_layout.activate()

            self.setGeometry(stack.rect())
            self.updateGeometry()

        layout = self.layout()
        if layout is not None:
            layout.activate()

        self.table.updateGeometry()
        self.table.viewport().update()
        self.table.update()
        self.updateGeometry()
        self.update()

        window = self.window()
        if window is not None:
            window.update()
            window.repaint()


class VariantManagerDialog(GlassDialog):
    def __init__(self, repair, parent=None):
        super().__init__(parent, f"Variantes · {repair.name}")
        self.repair = repair
        self.setWindowTitle(f"Variantes · {repair.name}")
        self.setMinimumSize(620, 420)
        self.resize(680, 470)

        root = QVBoxLayout(self)
        root.setContentsMargins(36, 34, 36, 30)
        root.setSpacing(14)

        title = QLabel(f"Variantes · {repair.name}")
        title.setStyleSheet("color:#292631; font-size:22px; font-weight:700; background:transparent;")
        root.addWidget(title)

        card = GlassCard(radius=20, shadow=False, tint="clear")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 16, 16, 16)

        self.list = QListWidget()
        self.list.setStyleSheet(
            """
            QListWidget {
                background: rgba(255,255,255,90);
                border: 1px solid rgba(255,255,255,145);
                border-radius: 14px;
                color: #403849;
                padding: 6px;
            }
            QListWidget::item {
                padding: 10px;
                border-radius: 10px;
            }
            QListWidget::item:selected {
                background: rgba(147,103,207,55);
                color: #3d2c4c;
            }
            """
        )
        card_layout.addWidget(self.list)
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
        self.list.clear()
        self.repair = get_repair_type(self.repair.id)

        for variant in self.repair.variants:
            item = QListWidgetItem(
                f"{variant.name} · "
                f"{'Sí' if variant.applies_warranty else 'No'} · "
                f"{variant.warranty_days} días · "
                f"{'Activa' if variant.active else 'Inactiva'}"
            )
            item.setData(Qt.ItemDataRole.UserRole, variant.id)
            self.list.addItem(item)

    def selected(self):
        item = self.list.currentItem()
        if not item:
            return None

        variant_id = item.data(Qt.ItemDataRole.UserRole)
        return next(
            (v for v in self.repair.variants if v.id == variant_id),
            None,
        )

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
