from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app.services.permission_service import has_permission
from app.services.repair_type_service import get_repair_types
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_message_box import GlassMessageBox
from app.views.repair_catalog_dialog import RepairTypeDialog, VariantManagerDialog


class WarrantyConfigView(QWidget):
    back_requested = Signal()

    def __init__(self, parent=None, user=None):
        super().__init__(parent)
        self.user = user or getattr(parent, 'user', None) or {}
        self.setObjectName("warrantyConfigView")
        self._variant_dialog = None
        self._build_ui()
        self.load()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(35, 30, 35, 24)
        root.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(12)

        back = GlassButton("← Regresar", variant=GlassButton.GHOST)
        back.setFixedWidth(125)
        back.clicked.connect(self.back_requested.emit)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)

        title = QLabel("Garantías")
        title.setObjectName("warrantyConfigTitle")

        subtitle = QLabel(
            "Configura la duración, aplicación y condiciones de garantía de cada tipo de reparación."
        )
        subtitle.setObjectName("warrantyConfigSubtitle")
        subtitle.setWordWrap(True)

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        header.addWidget(back)
        header.addLayout(title_box, 1)
        root.addLayout(header)

        card = GlassCard(radius=24, shadow=True, tint="soft")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(22, 20, 22, 20)
        card_layout.setSpacing(12)

        section = QLabel("CONFIGURACIÓN DE GARANTÍAS")
        section.setObjectName("warrantyConfigSection")
        card_layout.addWidget(section)

        hint = QLabel(
            "Los cambios aquí afectan nuevas garantías. Las garantías históricas conservan las condiciones con las que fueron creadas."
        )
        hint.setObjectName("warrantyConfigHint")
        hint.setWordWrap(True)
        card_layout.addWidget(hint)

        self.list_layout = QVBoxLayout()
        self.list_layout.setSpacing(8)
        card_layout.addLayout(self.list_layout, 1)

        root.addWidget(card, 1)

        self.setStyleSheet(
            """
            QWidget#warrantyConfigView {
                background: transparent;
            }
            QLabel#warrantyConfigTitle {
                color: #292631;
                font-size: 26px;
                font-weight: 700;
                background: transparent;
            }
            QLabel#warrantyConfigSubtitle {
                color: #898391;
                font-size: 13px;
                background: transparent;
            }
            QLabel#warrantyConfigSection {
                color: #5f5869;
                font-size: 12px;
                font-weight: 700;
                letter-spacing: 1px;
                background: transparent;
            }
            QLabel#warrantyConfigHint {
                color: #9a94a1;
                font-size: 11px;
                background: transparent;
            }
            """
        )

    def load(self):
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        repairs = get_repair_types()

        if not repairs:
            empty = QLabel("No hay tipos de reparación configurados todavía.")
            empty.setObjectName("warrantyConfigHint")
            self.list_layout.addWidget(empty)
            self.list_layout.addStretch(1)
            return

        for repair in repairs:
            row = GlassCard(radius=16, shadow=False, tint="clear")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(16, 12, 16, 12)
            row_layout.setSpacing(14)

            info = QVBoxLayout()
            info.setSpacing(2)

            name = QLabel(repair.name)
            name.setStyleSheet(
                "color:#403849; font-size:13px; font-weight:700; background:transparent;"
            )

            details = QLabel(
                f"{'Con garantía' if repair.applies_warranty else 'Sin garantía'}"
                f"  ·  {repair.warranty_days} días"
                f"  ·  {'Activa' if repair.active else 'Inactiva'}"
            )
            details.setStyleSheet(
                "color:#766d7d; font-size:11px; background:transparent;"
            )

            info.addWidget(name)
            info.addWidget(details)

            conditions = QLabel(
                repair.warranty_conditions.strip()
                or "Sin condiciones configuradas."
            )
            conditions.setWordWrap(True)
            conditions.setMaximumWidth(430)
            conditions.setStyleSheet(
                "color:#6f6876; font-size:11px; background:transparent;"
            )

            edit = GlassButton("Editar garantía", variant=GlassButton.SECONDARY)
            edit.setFixedWidth(125)
            edit.setEnabled(has_permission(self.user, "settings.warranties.manage"))
            edit.clicked.connect(
                lambda checked=False, r=repair: self.edit_repair(r)
            )

            row_layout.addLayout(info, 2)
            row_layout.addWidget(conditions, 3)
            row_layout.addWidget(edit, 0)

            if repair.has_variants:
                variants = GlassButton("Variantes", variant=GlassButton.GHOST)
                variants.setFixedWidth(92)
                variants.setEnabled(has_permission(self.user, "settings.warranties.manage"))
                variants.clicked.connect(
                    lambda checked=False, r=repair: self.manage_variants(r)
                )
                row_layout.addWidget(variants, 0)

            self.list_layout.addWidget(row)

        self.list_layout.addStretch(1)

    def edit_repair(self, repair):
        if not has_permission(self.user, "settings.warranties.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar reglas de garantía.")
            return

        dialog = RepairTypeDialog(repair, self.window())
        if dialog.exec() != RepairTypeDialog.DialogCode.Accepted:
            return

        try:
            from app.services.repair_type_service import save_repair_type

            save_repair_type(dialog.value())
            self.load()
        except Exception as exc:
            GlassMessageBox.warning(
                self,
                "No se pudo guardar",
                str(exc),
            )

    def manage_variants(self, repair):
        if not has_permission(self.user, "settings.warranties.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar reglas de garantía.")
            return

        dialog = VariantManagerDialog(repair, self.window())
        dialog.finished.connect(self._on_variant_dialog_finished)
        self._variant_dialog = dialog
        dialog.open()

    def _on_variant_dialog_finished(self, _result):
        self._variant_dialog = None
        self.load()
