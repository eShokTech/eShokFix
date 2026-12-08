import os
import shutil
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFileDialog,
    QMessageBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
    QTextEdit,
)

from app.models.evidence import ServiceOrderEvidence
from app.services.permission_service import has_permission
from app.services.session_security import protected_operation
from app.services.evidence_service import (
    create_evidence,
    delete_evidence,
    get_evidence,
    get_service_order_evidence,
    update_evidence,
)
from app.services.evidence_types import (
    EVIDENCE_TYPES,
    normalize_evidence_type,
)
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_dialog import GlassDialog
from app.ui.components.evidence_type_pill import EvidenceTypePill
from app.services.evidence_storage_service import (
    delete_stored_evidence,
    get_service_order_directory,
    store_evidence_file,
)
from app.services.service_order_service import (
    get_service_order,
)
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_message_box import GlassMessageBox


class EvidenceView(QWidget):
    """
    Vista interna de fotografías y evidencias de un expediente.

    Esta vista forma parte del QStackedWidget de ServicesView.
    No utiliza ventanas flotantes ni QDialog.
    """

    back_requested = Signal()

    def __init__(
        self,
        order_id: int,
        parent=None,
        user=None,
    ):
        super().__init__(parent)
        self.user = user or getattr(parent, "user", None) or {}

        self.order_id = order_id
        self.selected_evidence = None

        self.setObjectName(
            "evidenceView"
        )

        self.setup_ui()
        self.load_data()

    def setup_ui(self):
        self.setStyleSheet(
            """
            QWidget#evidenceView {
                background: #f7f7fb;
            }

            QPushButton#backButton {
                background: transparent;
                border: none;
                color: #6b46c1;
                font-size: 14px;
                font-weight: 600;
                padding: 8px 10px;
                border-radius: 8px;
            }

            QPushButton#backButton:hover {
                background: #f1edff;
            }

            QLabel#pageTitle {
                color: #292934;
                font-size: 27px;
                font-weight: 800;
            }

            QLabel#pageSubtitle {
                color: #888894;
                font-size: 14px;
                font-weight: 500;
            }

            QLabel#folioLabel {
                color: #6b46c1;
                font-size: 16px;
                font-weight: 800;
            }

            QPushButton#primaryButton {
                background: #6b46c1;
                color: white;
                border: none;
                border-radius: 9px;
                padding: 9px 16px;
                font-size: 12px;
                font-weight: 700;
            }

            QPushButton#primaryButton:hover {
                background: #5f3fa6;
            }

            QPushButton#secondaryButton {
                background: #eeeafc;
                color: #6b46c1;
                border: 1px solid #d8cef4;
                border-radius: 9px;
                padding: 9px 14px;
                font-size: 12px;
                font-weight: 700;
            }

            QPushButton#secondaryButton:hover {
                background: #e4dcf9;
            }

            QLabel#sectionTitle {
                color: #292934;
                font-size: 15px;
                font-weight: 700;
            }

            QLabel#emptyLabel {
                color: #9994a5;
                font-size: 13px;
                font-weight: 500;
            }

            QListWidget#evidenceGallery {
                background: #faf9fe;
                border: 1px solid #ebe7f3;
                border-radius: 10px;
                outline: none;
                padding: 8px;
            }

            QListWidget#evidenceGallery::item {
                background: white;
                border: 1px solid #e4e0eb;
                border-radius: 10px;
                margin: 0px;
                padding: 0px;
            }

            QListWidget#evidenceGallery::item:hover {
                border: 1px solid #cdbde8;
                background: #faf7ff;
            }

            QListWidget#evidenceGallery::item:selected {
                border: 2px solid #8b72d6;
                background: #f3effb;
            }

            QLabel#thumbnail {
                background: #f3f1f7;
                border: 1px solid #e3e0e8;
                border-radius: 7px;
                color: #aaa5b3;
                font-size: 11px;
            }

            QLabel#detailLabel {
                color: #858591;
                font-size: 11px;
                font-weight: 600;
            }

            QLabel#detailValue {
                color: #292934;
                font-size: 13px;
                font-weight: 700;
            }

            QLabel#detailDescription {
                color: #5f5a68;
                font-size: 13px;
            }

            QPushButton#disabledActionButton {
                background: #f1f0f4;
                color: #aaa6b1;
                border: 1px solid #e5e3e9;
                border-radius: 8px;
                padding: 8px 13px;
                font-size: 12px;
                font-weight: 600;
            }
            """
        )

        root = QVBoxLayout(
            self
        )

        root.setContentsMargins(
            24,
            18,
            24,
            22,
        )

        root.setSpacing(
            14
        )

        # ============================================================
        # HEADER
        # ============================================================

        header = GlassCard(radius=20, shadow=True, tint="soft")

        header.setObjectName(
            "headerFrame"
        )

        header.setFixedHeight(
            76
        )

        header_layout = QHBoxLayout(
            header
        )

        header_layout.setContentsMargins(
            0,
            0,
            14,
            0,
        )

        self.back_button = GlassButton(
            "←  Expediente",
            variant=GlassButton.GHOST,
        )
        self.back_button.setMinimumWidth(145)
        self.back_button.setMinimumHeight(44)

        self.back_button.clicked.connect(
            self.back_requested.emit
        )

        header_layout.addWidget(
            self.back_button
        )

        header_layout.addStretch()

        title_layout = QVBoxLayout()

        title_layout.setSpacing(
            0
        )

        self.page_title = QLabel(
            "Fotografías / Evidencias"
        )

        self.page_title.setObjectName(
            "pageTitle"
        )

        self.page_title.setAlignment(
            Qt.AlignCenter
        )

        self.page_subtitle = QLabel(
            "Evidencia visual del servicio"
        )

        self.page_subtitle.setObjectName(
            "pageSubtitle"
        )

        self.page_subtitle.setAlignment(
            Qt.AlignCenter
        )

        title_layout.addWidget(
            self.page_title
        )

        title_layout.addWidget(
            self.page_subtitle
        )

        header_layout.addLayout(
            title_layout
        )

        header_layout.addStretch()

        self.folio_label = QLabel(
            "-"
        )

        self.folio_label.setObjectName(
            "folioLabel"
        )

        header_layout.addWidget(
            self.folio_label
        )

        root.addWidget(
            header
        )

        # ============================================================
        # TOOLBAR
        # ============================================================

        toolbar = GlassCard(radius=18, shadow=True, tint="soft")

        toolbar.setObjectName(
            "toolbarFrame"
        )

        toolbar_layout = QHBoxLayout(
            toolbar
        )

        toolbar_layout.setContentsMargins(
            12,
            10,
            12,
            10,
        )

        toolbar_layout.setSpacing(
            8
        )

        self.add_button = GlassButton(
            "+ Agregar evidencia",
            variant=GlassButton.PRIMARY,
        )
        self.add_button.setMinimumWidth(165)
        self.add_button.setMinimumHeight(44)

        self.add_button.clicked.connect(
            self.add_evidence
        )

        toolbar_layout.addWidget(
            self.add_button
        )

        self.open_folder_button = GlassButton(
            "Abrir carpeta",
            variant=GlassButton.SECONDARY,
        )
        self.open_folder_button.setMinimumWidth(135)
        self.open_folder_button.setMinimumHeight(44)

        self.open_folder_button.clicked.connect(
            self.open_evidence_folder
        )

        toolbar_layout.addWidget(
            self.open_folder_button
        )

        toolbar_layout.addStretch()

        self.export_button = GlassButton(
            "Exportar fotos",
            variant=GlassButton.SECONDARY,
        )
        self.export_button.setMinimumWidth(135)
        self.export_button.setMinimumHeight(44)

        self.export_button.clicked.connect(
            self.export_evidence
        )

        toolbar_layout.addWidget(
            self.export_button
        )

        root.addWidget(
            toolbar
        )

        # ============================================================
        # MAIN CONTENT
        # ============================================================

        content_layout = QHBoxLayout()

        content_layout.setSpacing(
            14
        )

        # ------------------------------------------------------------
        # GALLERY
        # ------------------------------------------------------------

        gallery_card = GlassCard(radius=22, shadow=True, tint="soft")

        gallery_card.setObjectName(
            "galleryCard"
        )

        gallery_layout = QVBoxLayout(
            gallery_card
        )

        gallery_layout.setContentsMargins(
            14,
            14,
            14,
            14,
        )

        gallery_layout.setSpacing(
            10
        )

        gallery_title = QLabel(
            "Evidencias registradas"
        )

        gallery_title.setObjectName(
            "sectionTitle"
        )

        gallery_layout.addWidget(
            gallery_title
        )

        self.gallery = QListWidget()

        self.gallery.setObjectName(
            "evidenceGallery"
        )

        self.gallery.setViewMode(
            QListWidget.ViewMode.IconMode
        )

        self.gallery.setResizeMode(
            QListWidget.ResizeMode.Adjust
        )

        self.gallery.setMovement(
            QListWidget.Movement.Static
        )

        self.gallery.setSpacing(
            8
        )

        self.gallery.setGridSize(
            QSize(
                194,
                190,
            )
        )

        self.gallery.setItemAlignment(
            Qt.AlignmentFlag.AlignHCenter
        )

        self.gallery.setIconSize(
            self.gallery.iconSize()
        )

        self.gallery.setSelectionMode(
            QListWidget.SelectionMode.SingleSelection
        )

        self.gallery.itemSelectionChanged.connect(
            self.on_evidence_selected
        )

        gallery_layout.addWidget(
            self.gallery
        )

        self.empty_label = QLabel(
            "Este expediente todavía no tiene fotografías o evidencias."
        )

        self.empty_label.setObjectName(
            "emptyLabel"
        )

        self.empty_label.setAlignment(
            Qt.AlignCenter
        )

        self.empty_label.setVisible(
            False
        )

        gallery_layout.addWidget(
            self.empty_label
        )

        gallery_card.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding,
        )

        content_layout.addWidget(
            gallery_card,
            3,
        )

        # ------------------------------------------------------------
        # DETAILS
        # ------------------------------------------------------------

        details_card = GlassCard(radius=22, shadow=True, tint="soft")

        details_card.setObjectName(
            "detailsCard"
        )

        details_card.setMinimumWidth(
            260
        )

        details_layout = QVBoxLayout(
            details_card
        )

        details_layout.setContentsMargins(
            16,
            14,
            16,
            16,
        )

        details_layout.setSpacing(
            10
        )

        details_title = QLabel(
            "Evidencia seleccionada"
        )

        details_title.setObjectName(
            "sectionTitle"
        )

        details_layout.addWidget(
            details_title
        )

        self.detail_thumbnail = QLabel(
            "Sin selección"
        )

        self.detail_thumbnail.setObjectName(
            "thumbnail"
        )

        self.detail_thumbnail.setAlignment(
            Qt.AlignCenter
        )

        self.detail_thumbnail.setMinimumHeight(
            150
        )

        self.detail_thumbnail.setMaximumHeight(
            220
        )

        details_layout.addWidget(
            self.detail_thumbnail
        )

        self.detail_type_label = QLabel(
            "Tipo"
        )

        self.detail_type_label.setObjectName(
            "detailLabel"
        )

        details_layout.addWidget(
            self.detail_type_label
        )

        self.detail_type_value = EvidenceTypePill(
            "OTRO",
            parent=details_card,
        )

        details_layout.addWidget(
            self.detail_type_value,
            0,
            Qt.AlignmentFlag.AlignLeft,
        )

        self.detail_description_label = QLabel(
            "Descripción"
        )

        self.detail_description_label.setObjectName(
            "detailLabel"
        )

        details_layout.addWidget(
            self.detail_description_label
        )

        self.detail_description_value = QLabel(
            "-"
        )

        self.detail_description_value.setObjectName(
            "detailDescription"
        )

        self.detail_description_value.setWordWrap(
            True
        )

        details_layout.addWidget(
            self.detail_description_value
        )

        self.detail_path_label = QLabel(
            "Archivo"
        )

        self.detail_path_label.setObjectName(
            "detailLabel"
        )

        details_layout.addWidget(
            self.detail_path_label
        )

        self.detail_path_value = QLabel(
            "-"
        )

        self.detail_path_value.setObjectName(
            "detailDescription"
        )

        self.detail_path_value.setWordWrap(
            True
        )

        details_layout.addWidget(
            self.detail_path_value
        )

        details_layout.addStretch()

        actions_layout = QHBoxLayout()

        actions_layout.setSpacing(
            6
        )

        self.open_button = GlassButton(
            "Abrir",
            variant=GlassButton.SECONDARY,
        )
        self.open_button.setMinimumWidth(82)
        self.open_button.setMinimumHeight(40)

        self.edit_button = GlassButton(
            "Editar",
            variant=GlassButton.SECONDARY,
        )
        self.edit_button.setMinimumWidth(82)
        self.edit_button.setMinimumHeight(40)

        self.delete_button = GlassButton(
            "Eliminar",
            variant=GlassButton.SECONDARY,
        )
        self.delete_button.setMinimumWidth(90)
        self.delete_button.setMinimumHeight(40)

        for button in (
            self.open_button,
            self.edit_button,
            self.delete_button,
        ):
            button.setEnabled(
                False
            )

            actions_layout.addWidget(
                button
            )

        self.open_button.clicked.connect(
            self.open_evidence
        )

        self.edit_button.clicked.connect(
            self.edit_evidence
        )

        self.delete_button.clicked.connect(
            self.delete_selected_evidence
        )

        details_layout.addLayout(
            actions_layout
        )

        content_layout.addWidget(
            details_card,
            1,
        )

        root.addLayout(
            content_layout,
            1,
        )

    # ================================================================
    # DATA
    # ================================================================

    def load_data(self):
        """Carga el expediente y sus evidencias."""

        order = get_service_order(
            self.order_id
        )

        if order is None:
            self.page_subtitle.setText(
                "No se encontró el expediente"
            )

            self.folio_label.setText(
                "-"
            )

            self.set_empty_state(
                True
            )

            return

        self.folio_label.setText(
            self.format_folio(
                order.folio
            )
        )

        self.load_evidence()

    def load_evidence(self):
        """Carga todas las evidencias registradas."""

        self.gallery.blockSignals(
            True
        )

        self.gallery.clear()

        self.selected_evidence = None

        try:
            evidences = get_service_order_evidence(
                self.order_id
            )

        except Exception:
            evidences = []

        self.gallery.blockSignals(
            False
        )

        if not evidences:
            self.set_empty_state(
                True
            )

            self.clear_selection()

            return

        self.set_empty_state(
            False
        )

        for evidence in evidences:
            item = QListWidgetItem()

            item.setData(
                Qt.ItemDataRole.UserRole,
                evidence.id,
            )

            item.setToolTip(
                evidence.description
                or normalize_evidence_type(evidence.evidence_type)
                or "Evidencia"
            )

            thumbnail = self.create_thumbnail(
                evidence.file_path,
                evidence.evidence_type,
            )

            item.setSizeHint(
                thumbnail.sizeHint()
            )

            self.gallery.addItem(
                item
            )

            self.gallery.setItemWidget(
                item,
                thumbnail,
            )

        if self.gallery.count() > 0:
            self.gallery.setCurrentRow(
                0
            )

    # ================================================================
    # ADD EVIDENCE
    # ================================================================

    def add_evidence(self):
        if not has_permission(self.user, "services.evidence.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar evidencias del expediente.")
            return

        """Selecciona, almacena y registra una o varias evidencias."""

        order = get_service_order(
            self.order_id
        )

        if order is None:
            GlassMessageBox.warning(
                self,
                "Expediente no encontrado",
                "No se encontró el expediente asociado.",
            )

            return

        folio = self.format_folio(
            order.folio
        )

        category_dialog = GlassDialog(
            parent=self,
            title="Categoría de evidencia",
        )
        category_dialog.setMinimumSize(460, 240)
        category_dialog.resize(500, 280)

        category_layout = QVBoxLayout(category_dialog)
        category_layout.setContentsMargins(28, 24, 28, 24)
        category_layout.setSpacing(12)

        category_title = QLabel(
            "¿Qué tipo de evidencia vas a registrar?"
        )
        category_title.setStyleSheet(
            """
            QLabel {
                color: #292631;
                font-size: 18px;
                font-weight: 800;
            }
            """
        )
        category_title.setAlignment(Qt.AlignCenter)
        category_title.setWordWrap(True)
        category_layout.addWidget(category_title)

        category_box = GlassComboBox(category_dialog)
        category_box.setPlaceholderText("Seleccionar categoría...")
        category_box.addItems(
            (label, label)
            for label, _description in EVIDENCE_TYPES
        )
        category_layout.addWidget(category_box)

        category_hint = QLabel(
            "La categoría se aplicará a todas las imágenes seleccionadas."
        )
        category_hint.setStyleSheet(
            """
            QLabel {
                color: #777181;
                font-size: 12px;
            }
            """
        )
        category_hint.setAlignment(Qt.AlignCenter)
        category_hint.setWordWrap(True)
        category_layout.addWidget(category_hint)

        category_buttons = QHBoxLayout()
        category_buttons.setSpacing(10)
        category_buttons.setContentsMargins(0, 6, 0, 0)

        category_cancel = GlassButton(
            "Cancelar",
            variant=GlassButton.SECONDARY,
        )
        category_cancel.setMinimumSize(112, 44)

        category_continue = GlassButton(
            "Continuar",
            variant=GlassButton.PRIMARY,
        )
        category_continue.setMinimumSize(126, 44)

        category_buttons.addStretch()
        category_buttons.addWidget(category_cancel)
        category_buttons.addWidget(category_continue)
        category_layout.addLayout(category_buttons)

        category_result = {"accepted": False}

        def cancel_category():
            category_result["accepted"] = False
            category_dialog.reject()

        def continue_category():
            if category_box.currentIndex() < 0:
                GlassMessageBox.warning(
                    category_dialog,
                    "Categoría requerida",
                    "Selecciona una categoría antes de continuar.",
                )
                return

            category_result["accepted"] = True
            category_dialog.accept()

        category_cancel.clicked.connect(cancel_category)
        category_continue.clicked.connect(continue_category)

        category_dialog.exec()

        if not category_result["accepted"]:
            return

        selected_category = normalize_evidence_type(
            category_box.currentText()
        )

        file_paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Seleccionar fotografías o evidencias",
            "",
            (
                "Imágenes (*.jpg *.jpeg *.png *.webp);;"
                "JPG (*.jpg);;"
                "JPEG (*.jpeg);;"
                "PNG (*.png);;"
                "WEBP (*.webp)"
            ),
        )

        if not file_paths:
            return

        stored_files = []
        failed_files = []

        for source_path in file_paths:
            destination_path = None

            try:
                destination_path = store_evidence_file(
                    source_path,
                    folio,
                )

                evidence = ServiceOrderEvidence(
                    service_order_id=self.order_id,
                    file_path=str(
                        destination_path
                    ),
                    evidence_type=selected_category,
                    description="",
                )

                create_evidence(
                    evidence
                )

                stored_files.append(
                    destination_path
                )

            except Exception as exc:
                if destination_path is not None:
                    try:
                        delete_stored_evidence(
                            destination_path
                        )

                    except Exception:
                        pass

                failed_files.append(
                    (
                        Path(
                            source_path
                        ).name,
                        str(exc),
                    )
                )

        self.load_evidence()

        if failed_files:
            failed_names = "\\n".join(
                f"• {name}: {error}"
                for name, error in failed_files
            )

            if stored_files:
                GlassMessageBox.warning(
                    self,
                    "Evidencias agregadas parcialmente",
                    (
                        f"Se agregaron {len(stored_files)} "
                        f"de {len(file_paths)} evidencias.\\n\\n"
                        f"No se pudieron agregar:\\n"
                        f"{failed_names}"
                    ),
                )

            else:
                GlassMessageBox.critical(
                    self,
                    "No se pudieron agregar las evidencias",
                    (
                        "Ninguna evidencia pudo registrarse.\\n\\n"
                        f"{failed_names}"
                    ),
                )

        elif stored_files:
            GlassMessageBox.information(
                self,
                "Evidencias agregadas",
                (
                    f"Se agregaron correctamente "
                    f"{len(stored_files)} "
                    f"{'evidencia' if len(stored_files) == 1 else 'evidencias'}."
                ),
            )

    # ================================================================
    # GALLERY
    # ================================================================

    def create_thumbnail(
        self,
        file_path,
        evidence_type="",
    ):
        """Crea el widget visual de una miniatura."""

        container = QWidget()

        container.setFixedSize(
            194,
            190,
        )

        layout = QVBoxLayout(
            container
        )

        layout.setContentsMargins(
            24,
            6,
            24,
            6,
        )
        layout.setAlignment(
            Qt.AlignmentFlag.AlignHCenter
        )

        layout.setSpacing(
            4
        )

        thumbnail = QLabel()

        thumbnail.setObjectName(
            "thumbnail"
        )

        thumbnail.setAlignment(
            Qt.AlignCenter
        )

        thumbnail.setFixedSize(
            146,
            116,
        )

        path = Path(
            file_path
        )

        if path.exists() and path.is_file():
            pixmap = QPixmap(
                str(path)
            )

            if not pixmap.isNull():
                scaled = pixmap.scaled(
                    136,
                    106,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )

                thumbnail.setPixmap(
                    scaled
                )

            else:
                thumbnail.setText(
                    "Imagen no disponible"
                )

        else:
            thumbnail.setText(
                "Archivo no encontrado"
            )

        category = QLabel(
            normalize_evidence_type(evidence_type)
        )

        category.setAlignment(
            Qt.AlignCenter
        )

        category.setWordWrap(
            True
        )

        category.setStyleSheet(
            """
            QLabel {
                color: #6b46c1;
                font-size: 10px;
                font-weight: 800;
                padding: 1px 4px;
            }
            """
        )

        filename = QLabel(
            path.name
            if path.name
            else "Evidencia"
        )

        filename.setAlignment(
            Qt.AlignCenter
        )

        filename.setWordWrap(
            False
        )

        filename.setFixedWidth(
            146
        )

        filename.setStyleSheet(
            """
            QLabel {
                color: #6f6a78;
                font-size: 10px;
                font-weight: 600;
            }
            """
        )

        layout.addWidget(
            thumbnail,
            0,
            Qt.AlignmentFlag.AlignHCenter,
        )

        layout.addWidget(
            category,
            0,
            Qt.AlignmentFlag.AlignHCenter,
        )

        layout.addWidget(
            filename,
            0,
            Qt.AlignmentFlag.AlignHCenter,
        )

        return container

    def on_evidence_selected(self):
        """Actualiza el panel con la evidencia seleccionada."""

        selected_items = (
            self.gallery.selectedItems()
        )

        if not selected_items:
            self.clear_selection()

            return

        item = selected_items[0]

        evidence_id = item.data(
            Qt.ItemDataRole.UserRole
        )

        self.selected_evidence = None

        try:
            evidences = get_service_order_evidence(
                self.order_id
            )

            self.selected_evidence = next(
                (
                    evidence
                    for evidence in evidences
                    if evidence.id == evidence_id
                ),
                None,
            )

        except Exception:
            self.selected_evidence = None

        if self.selected_evidence is None:
            self.clear_selection()

            return

        evidence = self.selected_evidence

        self.detail_type_value.set_type(
            normalize_evidence_type(
                evidence.evidence_type
            )
        )

        self.detail_description_value.setText(
            evidence.description
            or "Sin descripción"
        )

        self.detail_path_value.setText(
            evidence.file_path
            or "-"
        )

        self.load_detail_thumbnail(
            evidence.file_path
        )

        self.open_button.setEnabled(
            True
        )

        self.edit_button.setEnabled(
            True
        )

        self.delete_button.setEnabled(
            True
        )

    def load_detail_thumbnail(
        self,
        file_path,
    ):
        """Carga la imagen seleccionada en el panel lateral."""

        path = Path(
            file_path
        )

        if not path.exists() or not path.is_file():
            self.detail_thumbnail.clear()

            self.detail_thumbnail.setText(
                "Archivo no encontrado"
            )

            return

        pixmap = QPixmap(
            str(path)
        )

        if pixmap.isNull():
            self.detail_thumbnail.clear()

            self.detail_thumbnail.setText(
                "Imagen no disponible"
            )

            return

        scaled = pixmap.scaled(
            220,
            180,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )

        self.detail_thumbnail.setPixmap(
            scaled
        )

    def clear_selection(self):
        """Limpia la información de la evidencia seleccionada."""

        self.selected_evidence = None

        self.detail_thumbnail.clear()

        self.detail_thumbnail.setText(
            "Sin selección"
        )

        self.detail_type_value.set_type(
            "OTRO"
        )

        self.detail_description_value.setText(
            "-"
        )

        self.detail_path_value.setText(
            "-"
        )

        self.open_button.setEnabled(
            False
        )

        self.edit_button.setEnabled(
            False
        )

        self.delete_button.setEnabled(
            False
        )

    # ================================================================
    # OPEN EVIDENCE
    # ================================================================

    def open_evidence(self):
        """Abre la evidencia seleccionada con la aplicación predeterminada de Windows."""

        if self.selected_evidence is None:
            return

        file_path = Path(
            self.selected_evidence.file_path
        )

        if not file_path.exists() or not file_path.is_file():
            GlassMessageBox.warning(
                self,
                "Archivo no encontrado",
                "El archivo de la evidencia ya no existe en la ubicación registrada.",
            )

            return

        try:
            os.startfile(
                str(file_path)
            )

        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo abrir la evidencia",
                (
                    "Windows no pudo abrir el archivo.\n\n"
                    f"{exc}"
                ),
            )

    # ================================================================
    # FOLDER / EXPORT
    # ================================================================

    def open_evidence_folder(self):
        """Abre la carpeta física de evidencias del expediente."""

        try:
            directory = self.get_service_order_directory()
            directory.mkdir(parents=True, exist_ok=True)
            os.startfile(str(directory))

        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo abrir la carpeta",
                f"No fue posible abrir la carpeta de evidencias.\n\n{exc}",
            )

    def export_evidence(self):
        """Exporta una copia de todas las evidencias del expediente."""

        try:
            evidences = get_service_order_evidence(self.order_id)

        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudieron cargar las evidencias",
                f"No fue posible preparar la exportación.\n\n{exc}",
            )
            return

        existing = [
            evidence
            for evidence in evidences
            if Path(evidence.file_path).is_file()
        ]

        if not existing:
            GlassMessageBox.warning(
                self,
                "Sin evidencias para exportar",
                "Este expediente no tiene archivos de evidencia disponibles para exportar.",
            )
            return

        destination = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta de destino",
        )

        if not destination:
            return

        with protected_operation(self, "Exportación de evidencias"):
            destination_path = Path(destination)
            exported = 0
            failed = []
    
            for evidence in existing:
                source = Path(evidence.file_path)
                target = destination_path / source.name
    
                if target.exists():
                    stem = source.stem
                    suffix = source.suffix
                    counter = 2
                    while target.exists():
                        target = destination_path / f"{stem} ({counter}){suffix}"
                        counter += 1
    
                try:
                    shutil.copy2(source, target)
                    exported += 1
                except Exception as exc:
                    failed.append(f"{source.name}: {exc}")
    
            if failed:
                details = "\n".join(f"• {item}" for item in failed)
                GlassMessageBox.warning(
                    self,
                    "Exportación parcial",
                    (
                        f"Se exportaron {exported} de {len(existing)} evidencias.\n\n"
                        f"No se pudieron exportar:\n{details}"
                    ),
                )
            else:
                GlassMessageBox.information(
                    self,
                    "Exportación completada",
                    f"Se exportaron correctamente {exported} evidencias.",
                )

    # ================================================================
    # EDIT / DELETE EVIDENCE
    # ================================================================

    def edit_evidence(self):
        if not has_permission(self.user, "services.evidence.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar evidencias del expediente.")
            return

        """Edita el tipo y la descripción de la evidencia seleccionada."""

        if self.selected_evidence is None:
            return

        current = self.selected_evidence

        dialog = GlassDialog(
            parent=self,
            title="Editar evidencia",
        )
        dialog.setMinimumSize(460, 300)
        dialog.resize(520, 340)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(12)

        title = QLabel("Editar evidencia")
        title.setStyleSheet(
            """
            QLabel {
                color: #292631;
                font-size: 20px;
                font-weight: 800;
            }
            """
        )
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        category_label = QLabel("Categoría")
        category_label.setStyleSheet(
            """
            QLabel {
                color: #66606f;
                font-size: 12px;
                font-weight: 700;
            }
            """
        )
        layout.addWidget(category_label)

        category_box = GlassComboBox(dialog)
        category_box.setPlaceholderText("Seleccionar categoría...")
        category_box.addItems(
            (label, label)
            for label, _description in EVIDENCE_TYPES
        )

        current_type = normalize_evidence_type(
            current.evidence_type
        )

        try:
            current_index = next(
                index
                for index, (label, _description) in enumerate(EVIDENCE_TYPES)
                if label == current_type
            )
        except StopIteration:
            current_index = -1

        category_box.setCurrentIndex(current_index)
        layout.addWidget(category_box)

        description_label = QLabel("Descripción")
        description_label.setStyleSheet(
            """
            QLabel {
                color: #66606f;
                font-size: 12px;
                font-weight: 700;
            }
            """
        )
        layout.addWidget(description_label)

        description_edit = QTextEdit()
        description_edit.setPlainText(
            current.description or ""
        )
        description_edit.setMinimumHeight(90)
        description_edit.setStyleSheet(
            """
            QTextEdit {
                background: rgba(255, 255, 255, 220);
                color: #292532;
                border: 1px solid #e8e2ee;
                border-radius: 10px;
                padding: 8px;
                font-size: 13px;
            }

            QTextEdit:focus {
                border: 1px solid #8b72d6;
            }
            """
        )
        layout.addWidget(description_edit)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)

        cancel_button = GlassButton(
            "Cancelar",
            variant=GlassButton.SECONDARY,
        )
        cancel_button.setMinimumHeight(42)

        save_button = GlassButton(
            "Guardar",
            variant=GlassButton.PRIMARY,
        )
        save_button.setMinimumHeight(42)

        buttons.addStretch()
        buttons.addWidget(cancel_button)
        buttons.addWidget(save_button)

        layout.addLayout(buttons)

        result = {"accepted": False}

        def cancel():
            result["accepted"] = False
            dialog.reject()

        def save():
            if category_box.currentIndex() < 0:
                GlassMessageBox.warning(
                    dialog,
                    "Categoría requerida",
                    "Selecciona una categoría para guardar la evidencia.",
                )
                return

            result["accepted"] = True
            dialog.accept()

        cancel_button.clicked.connect(cancel)
        save_button.clicked.connect(save)

        dialog.exec()

        if not result["accepted"]:
            return

        try:
            fresh = get_evidence(current.id)
            if fresh is None:
                raise ValueError("La evidencia ya no existe.")

            fresh.evidence_type = normalize_evidence_type(
                category_box.currentText()
            )
            fresh.description = description_edit.toPlainText().strip()
            update_evidence(fresh)

            self.load_evidence()

            GlassMessageBox.information(
                self,
                "Evidencia actualizada",
                "Los datos de la evidencia se actualizaron correctamente.",
            )

        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo actualizar",
                f"No fue posible actualizar la evidencia.\n\n{exc}",
            )

    def delete_selected_evidence(self):
        if not has_permission(self.user, "services.evidence.manage"):
            GlassMessageBox.warning(self, "Acción no permitida", "Tu rol no tiene permiso para modificar evidencias del expediente.")
            return

        """Elimina la evidencia seleccionada de la BD y del almacenamiento."""

        if self.selected_evidence is None:
            return

        evidence = self.selected_evidence

        confirmation = GlassMessageBox.question(
            self,
            "Eliminar evidencia",
            (
                "¿Seguro que deseas eliminar esta evidencia?\n\n"
                "El registro y el archivo físico serán eliminados."
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if confirmation != QMessageBox.Yes:
            return

        try:
            file_path = Path(evidence.file_path)
            delete_evidence(evidence.id)

            if file_path.exists() and file_path.is_file():
                try:
                    delete_stored_evidence(file_path)
                except Exception as exc:
                    GlassMessageBox.warning(
                        self,
                        "Evidencia eliminada con advertencia",
                        (
                            "El registro fue eliminado correctamente, pero no se pudo borrar "
                            f"el archivo físico.\n\n{exc}"
                        ),
                    )

            self.load_evidence()

            GlassMessageBox.information(
                self,
                "Evidencia eliminada",
                "La evidencia fue eliminada correctamente.",
            )

        except Exception as exc:
            GlassMessageBox.critical(
                self,
                "No se pudo eliminar",
                f"No fue posible eliminar la evidencia.\n\n{exc}",
            )

    # ================================================================
    # VISUAL STATE
    # ================================================================

    def set_empty_state(
        self,
        empty,
    ):
        """Controla el estado visual de la galería vacía."""

        self.empty_label.setVisible(
            empty
        )

        self.gallery.setVisible(
            not empty
        )

    # ================================================================
    # HELPERS
    # ================================================================

    def format_folio(
        self,
        folio,
    ):
        """Formatea el folio para mostrarlo en pantalla."""

        folio = str(
            folio or ""
        ).strip()

        if not folio:
            return "-"

        if folio.upper().startswith(
            "ORD-"
        ):
            return folio.upper()

        try:
            return f"ORD-{int(folio):05d}"

        except (
            TypeError,
            ValueError,
        ):
            return folio

    def get_service_order_directory(self):
        """Obtiene la carpeta física del expediente."""

        order = get_service_order(
            self.order_id
        )

        if order is None:
            raise ValueError(
                "El expediente no existe."
            )

        return get_service_order_directory(
            self.format_folio(
                order.folio
            )
        )
