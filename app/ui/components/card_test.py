"""
eShokFix
GlassCard Visual Test
"""

import sys

from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.glass_card import GlassCard
from app.ui.theme.colors import Colors
from app.ui.theme.spacing import Spacing
from app.ui.theme.theme import Theme
from app.ui.theme.typography import Typography


class CardTestWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • GlassCard Test"
        )

        self.resize(
            820,
            520,
        )

        self._build_ui()

    def _build_ui(self):

        central = QWidget()

        central.setStyleSheet(
            f"""
            QWidget {{
                background-color: {Colors.BACKGROUND};
            }}
            """
        )

        layout = QVBoxLayout(
            central
        )

        layout.setContentsMargins(
            Spacing.GIANT,
            Spacing.GIANT,
            Spacing.GIANT,
            Spacing.GIANT,
        )

        layout.setSpacing(
            Spacing.XL
        )

        # =====================================================
        # TITLE
        # =====================================================

        title = QLabel(
            "GlassCard"
        )

        title.setFont(
            Typography.display()
        )

        subtitle = QLabel(
            "Superficie visual base de eShokFix"
        )

        subtitle.setFont(
            Typography.body()
        )

        subtitle.setStyleSheet(
            f"""
            color: {Colors.TEXT_SECONDARY};
            """
        )

        layout.addWidget(
            title
        )

        layout.addWidget(
            subtitle
        )

        # =====================================================
        # CARD
        # =====================================================

        card = GlassCard()

        card_layout = QVBoxLayout(
            card
        )

        card_layout.setContentsMargins(
            Spacing.XXXL,
            Spacing.XXXL,
            Spacing.XXXL,
            Spacing.XXXL,
        )

        card_layout.setSpacing(
            Spacing.LG
        )

        card_title = QLabel(
            "Información del cliente"
        )

        card_title.setFont(
            Typography.title()
        )

        card_description = QLabel(
            "Esta superficie será reutilizada en Clientes, "
            "Servicios, Expedientes, Caja y demás módulos."
        )

        card_description.setFont(
            Typography.body()
        )

        card_description.setWordWrap(
            True
        )

        card_description.setStyleSheet(
            f"""
            color: {Colors.TEXT_SECONDARY};
            """
        )

        value = QLabel(
            "eShokFix"
        )

        value.setFont(
            Typography.section()
        )

        value.setStyleSheet(
            f"""
            color: {Colors.BRAND};
            """
        )

        card_layout.addWidget(
            card_title
        )

        card_layout.addWidget(
            card_description
        )

        card_layout.addSpacing(
            Spacing.SM
        )

        card_layout.addWidget(
            value
        )

        card_layout.addStretch()

        layout.addWidget(
            card
        )

        layout.addStretch()

        self.setCentralWidget(
            central
        )


def main():

    app = QApplication(
        sys.argv
    )

    Theme.apply(
        app
    )

    window = CardTestWindow()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()