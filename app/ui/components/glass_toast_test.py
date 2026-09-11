from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_toast import GlassToast


class GlassToastTest(QDialog):
    """
    Laboratorio visual de GlassToast.
    """

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • Glass Toast Lab"
        )

        self.resize(
            900,
            620,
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
        # Header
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

        title = QLabel("GlassToast")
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
            "Notificaciones breves para confirmar acciones "
            "sin interrumpir el flujo de trabajo."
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
        layout.addSpacing(32)

        # ---------------------------------------------------------
        # Toast preview
        # ---------------------------------------------------------

        self.toast = GlassToast(
            "Servicio guardado correctamente",
            self,
            variant=GlassToast.SUCCESS,
            duration=0,
        )

        self.toast.setGeometry(
            300,
            205,
            300,
            62,
        )

        self.toast.showToast()

        layout.addStretch(1)

        # ---------------------------------------------------------
        # Controls
        # ---------------------------------------------------------

        buttons = QHBoxLayout()
        buttons.setSpacing(10)

        success = QPushButton("Éxito")
        info = QPushButton("Información")
        warning = QPushButton("Advertencia")
        error = QPushButton("Error")

        for button in (
            success,
            info,
            warning,
            error,
        ):
            button.setFixedHeight(38)
            button.setStyleSheet(
                """
                QPushButton {
                    background: rgba(255,255,255,185);
                    color: #4A4050;
                    border: 1px solid rgba(210,198,220,150);
                    border-radius: 12px;
                    padding: 0 16px;
                }

                QPushButton:hover {
                    background: rgba(255,255,255,225);
                    border: 1px solid rgba(139,88,199,120);
                }

                QPushButton:pressed {
                    background: rgba(238,232,244,230);
                }
                """
            )

        buttons.addStretch(1)
        buttons.addWidget(success)
        buttons.addWidget(info)
        buttons.addWidget(warning)
        buttons.addWidget(error)
        buttons.addStretch(1)

        layout.addLayout(buttons)

        layout.addSpacing(16)

        note = QLabel(
            "Selecciona un tipo de notificación para probarlo."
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

        # ---------------------------------------------------------
        # Connections
        # ---------------------------------------------------------

        success.clicked.connect(
            lambda: self.show_toast(
                "Servicio guardado correctamente",
                GlassToast.SUCCESS,
            )
        )

        info.clicked.connect(
            lambda: self.show_toast(
                "La garantía sigue activa",
                GlassToast.INFO,
            )
        )

        warning.clicked.connect(
            lambda: self.show_toast(
                "Falta información en el expediente",
                GlassToast.WARNING,
            )
        )

        error.clicked.connect(
            lambda: self.show_toast(
                "No se pudo guardar el servicio",
                GlassToast.ERROR,
            )
        )

    def show_toast(
        self,
        message,
        variant,
    ):
        self.toast.hide()

        self.toast = GlassToast(
            message,
            self,
            variant=variant,
            duration=2200,
        )

        self.toast.setGeometry(
            300,
            205,
            300,
            62,
        )

        self.toast.showToast()

    def resizeEvent(self, event):
        self.canvas.setGeometry(
            self.rect()
        )

        super().resizeEvent(event)


if __name__ == "__main__":
    app = QApplication([])

    window = GlassToastTest()
    window.show()

    app.exec()