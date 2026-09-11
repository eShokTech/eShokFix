from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QLabel,
    QVBoxLayout,
    QHBoxLayout,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_dialog import GlassDialog


class DialogPreview(GlassDialog):
    """
    Preview visual de GlassDialog.
    """

    def __init__(self, parent=None):
        super().__init__(
            parent=parent,
            title="Confirmación",
        )

        self.setWindowTitle("Confirmación")
        self.resize(560, 360)

        root = QVBoxLayout(self)
        root.setContentsMargins(
            48,
            36,
            48,
            36,
        )
        root.setSpacing(0)

        # ---------------------------------------------------------
        # Eyebrow
        # ---------------------------------------------------------

        eyebrow = QLabel("CONFIRMACIÓN")
        eyebrow.setStyleSheet(
            """
            QLabel {
                color: #8B58C7;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1.4px;
                background: transparent;
            }
            """
        )

        root.addWidget(eyebrow)
        root.addSpacing(10)

        # ---------------------------------------------------------
        # Title
        # ---------------------------------------------------------

        title = QLabel("¿Entregar este equipo?")
        title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        title.setWordWrap(True)
        title.setStyleSheet(
            """
            QLabel {
                color: #342B3B;
                font-size: 23px;
                font-weight: 700;
                background: transparent;
            }
            """
        )

        root.addWidget(title)
        root.addSpacing(12)

        # ---------------------------------------------------------
        # Description
        # ---------------------------------------------------------

        description = QLabel(
            "El equipo cambiará a estado ENTREGADO "
            "y comenzará a contar su periodo de garantía."
        )
        description.setWordWrap(True)
        description.setMaximumWidth(400)
        description.setStyleSheet(
            """
            QLabel {
                color: #756A7C;
                font-size: 12px;
                font-weight: 400;
                background: transparent;
            }
            """
        )

        root.addWidget(description)
        root.addSpacing(18)

        # ---------------------------------------------------------
        # Status
        # ---------------------------------------------------------

        status = QLabel("EN PROCESO")
        status.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        status.setFixedHeight(30)
        status.setMinimumWidth(112)
        status.setStyleSheet(
            """
            QLabel {
                color: #7446A9;
                background: rgba(139, 88, 199, 24);
                border: 1px solid rgba(139, 88, 199, 75);
                border-radius: 15px;
                padding: 0 14px;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 0.7px;
            }
            """
        )

        root.addWidget(status)

        root.addStretch(1)

        # ---------------------------------------------------------
        # Buttons
        # ---------------------------------------------------------

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        buttons.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        cancel_button = GlassButton(
            "Cancelar",
            variant=GlassButton.SECONDARY,
        )

        deliver_button = GlassButton(
            "Entregar",
            variant=GlassButton.PRIMARY,
        )

        buttons.addStretch(1)
        buttons.addWidget(cancel_button)
        buttons.addWidget(deliver_button)
        buttons.addStretch(1)

        root.addLayout(buttons)

        cancel_button.clicked.connect(
            self.reject
        )

        deliver_button.clicked.connect(
            self.accept
        )


class GlassDialogTest(QDialog):
    """
    Laboratorio visual de GlassDialog.
    """

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • Glass Dialog Lab"
        )

        self.resize(
            900,
            620,
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            False,
        )

        self.canvas = AppCanvas(self)

        card = GlassCard(
            self.canvas,
            tint="soft",
            radius=26,
            shadow=True,
        )

        card.setGeometry(
            70,
            70,
            760,
            480,
        )

        layout = QVBoxLayout(card)
        layout.setContentsMargins(
            46,
            42,
            46,
            42,
        )
        layout.setSpacing(0)

        # ---------------------------------------------------------
        # Lab header
        # ---------------------------------------------------------

        eyebrow = QLabel("ESHOKFIX • VISUAL LAB")
        eyebrow.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        eyebrow.setStyleSheet(
            """
            QLabel {
                color: #8B58C7;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1.5px;
                background: transparent;
            }
            """
        )

        layout.addWidget(eyebrow)
        layout.addSpacing(10)

        title = QLabel("GlassDialog")
        title.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        title.setStyleSheet(
            """
            QLabel {
                color: #342B3B;
                font-size: 28px;
                font-weight: 700;
                background: transparent;
            }
            """
        )

        layout.addWidget(title)
        layout.addSpacing(10)

        description = QLabel(
            "Superficie flotante para confirmaciones, "
            "alertas, edición y diálogos administrativos."
        )
        description.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        description.setWordWrap(True)
        description.setStyleSheet(
            """
            QLabel {
                color: #756A7C;
                font-size: 12px;
                background: transparent;
            }
            """
        )

        layout.addWidget(description)
        layout.addStretch(1)

        # ---------------------------------------------------------
        # Launcher
        # ---------------------------------------------------------

        open_button = GlassButton(
            "Abrir diálogo",
            variant=GlassButton.PRIMARY,
        )

        layout.addWidget(
            open_button,
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

        layout.addSpacing(16)

        note = QLabel(
            "La composición interna del diálogo "
            "mantiene todos sus elementos centrados."
        )
        note.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        note.setStyleSheet(
            """
            QLabel {
                color: #918796;
                font-size: 10px;
                background: transparent;
            }
            """
        )

        layout.addWidget(note)

        open_button.clicked.connect(
            self.open_dialog
        )

    def open_dialog(self):
        dialog = DialogPreview(self)
        dialog.exec()

    def resizeEvent(self, event):
        self.canvas.setGeometry(
            self.rect()
        )
        super().resizeEvent(event)


if __name__ == "__main__":
    app = QApplication([])

    window = GlassDialogTest()
    window.show()

    app.exec()