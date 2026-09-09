import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard


class CanvasTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("eShokFix • Visual Lab V2")

        self.resize(1180, 720)

        self._build_ui()

    def _build_ui(self):
        canvas = AppCanvas(self)

        root = QVBoxLayout(canvas)
        root.setContentsMargins(58, 48, 58, 52)
        root.setSpacing(24)

        # ---------------------------------------------------------
        # Header
        # ---------------------------------------------------------

        title = QLabel("eShokFix")
        title.setFont(
            QFont(
                "Segoe UI",
                28,
                QFont.Weight.Bold,
            )
        )
        title.setStyleSheet(
            "color: #30263A; background: transparent;"
        )

        subtitle = QLabel(
            "Visual system • Glass surfaces • Depth • Motion"
        )
        subtitle.setFont(
            QFont(
                "Segoe UI",
                12,
                QFont.Weight.Normal,
            )
        )
        subtitle.setStyleSheet(
            "color: #766B80; background: transparent;"
        )

        header = QVBoxLayout()
        header.setSpacing(4)
        header.addWidget(title)
        header.addWidget(subtitle)

        root.addLayout(header)

        # ---------------------------------------------------------
        # Main row
        # ---------------------------------------------------------

        row = QHBoxLayout()
        row.setSpacing(24)

        # ---------------------------------------------------------
        # Main glass card
        # ---------------------------------------------------------

        main_card = GlassCard(
            tint="soft",
            radius=26,
            shadow=True,
        )

        main_layout = QVBoxLayout(main_card)
        main_layout.setContentsMargins(
            30,
            28,
            30,
            30,
        )
        main_layout.setSpacing(18)

        eyebrow = QLabel("SERVICES")
        eyebrow.setFont(
            QFont(
                "Segoe UI",
                10,
                QFont.Weight.Bold,
            )
        )
        eyebrow.setStyleSheet(
            "color: #8C65B5; background: transparent;"
        )

        main_title = QLabel("Servicio en proceso")
        main_title.setFont(
            QFont(
                "Segoe UI",
                21,
                QFont.Weight.Bold,
            )
        )
        main_title.setStyleSheet(
            "color: #33283C; background: transparent;"
        )

        description = QLabel(
            "Samsung Galaxy A16 5G\n"
            "Cambio de pantalla • Diagnóstico confirmado"
        )
        description.setWordWrap(True)
        description.setFont(
            QFont(
                "Segoe UI",
                12,
                QFont.Weight.Normal,
            )
        )
        description.setStyleSheet(
            "color: #71667A; background: transparent;"
        )

        status = QLabel("  EN PROCESO  ")
        status.setFixedHeight(28)
        status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        status.setFont(
            QFont(
                "Segoe UI",
                10,
                QFont.Weight.DemiBold,
            )
        )
        status.setStyleSheet(
            """
            QLabel {
                color: #694B88;
                background: rgba(190, 158, 222, 90);
                border: 1px solid rgba(159, 121, 198, 85);
                border-radius: 14px;
                padding-left: 10px;
                padding-right: 10px;
            }
            """
        )

        main_layout.addWidget(eyebrow)
        main_layout.addWidget(main_title)
        main_layout.addWidget(description)
        main_layout.addSpacing(4)
        main_layout.addWidget(status, 0, Qt.AlignmentFlag.AlignLeft)
        main_layout.addStretch()

        buttons = QHBoxLayout()
        buttons.setSpacing(10)

        primary = GlassButton(
            "Guardar",
            variant=GlassButton.PRIMARY,
        )

        secondary = GlassButton(
            "Ver expediente",
            variant=GlassButton.SECONDARY,
        )

        buttons.addWidget(primary)
        buttons.addWidget(secondary)

        main_layout.addLayout(buttons)

        # ---------------------------------------------------------
        # Secondary glass card
        # ---------------------------------------------------------

        side_card = GlassCard(
            tint="purple",
            radius=26,
            shadow=True,
        )

        side_layout = QVBoxLayout(side_card)
        side_layout.setContentsMargins(
            28,
            28,
            28,
            28,
        )
        side_layout.setSpacing(16)

        side_title = QLabel("Interacción")
        side_title.setFont(
            QFont(
                "Segoe UI",
                18,
                QFont.Weight.Bold,
            )
        )
        side_title.setStyleSheet(
            "color: #3A2C46; background: transparent;"
        )

        side_text = QLabel(
            "Pasa el cursor y presiona los botones.\n"
            "La superficie debe reaccionar con profundidad."
        )
        side_text.setWordWrap(True)
        side_text.setFont(
            QFont(
                "Segoe UI",
                11,
            )
        )
        side_text.setStyleSheet(
            "color: #766A80; background: transparent;"
        )

        side_layout.addWidget(side_title)
        side_layout.addWidget(side_text)
        side_layout.addSpacing(12)

        purple_button = GlassButton(
            "Acción principal",
            variant=GlassButton.PRIMARY,
        )

        clear_button = GlassButton(
            "Acción secundaria",
            variant=GlassButton.GHOST,
        )

        side_layout.addWidget(purple_button)
        side_layout.addWidget(clear_button)

        side_layout.addStretch()

        row.addWidget(main_card, 2)
        row.addWidget(side_card, 1)

        root.addLayout(row, 1)

        # ---------------------------------------------------------
        # Footer test strip
        # ---------------------------------------------------------

        footer = GlassCard(
            tint="clear",
            radius=20,
            shadow=True,
        )

        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(
            22,
            12,
            22,
            12,
        )

        footer_label = QLabel(
            "NORMAL  •  HOVER  •  PRESS  •  ACTIVE"
        )

        footer_label.setFont(
            QFont(
                "Segoe UI",
                10,
                QFont.Weight.DemiBold,
            )
        )

        footer_label.setStyleSheet(
            "color: #806C91; background: transparent;"
        )

        footer_layout.addWidget(footer_label)

        footer_layout.addStretch()

        footer_button = GlassButton(
            "Probar",
            variant=GlassButton.PRIMARY,
        )

        footer_button.setFixedWidth(110)

        footer_layout.addWidget(footer_button)

        root.addWidget(footer)


def main():
    app = QApplication(sys.argv)

    window = CanvasTest()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()