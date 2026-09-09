"""
eShokFix
GlassButton Visual Test

Prueba aislada del sistema de botones UI/UX.
"""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.glass_button import GlassButton
from app.ui.theme.colors import Colors
from app.ui.theme.spacing import Spacing
from app.ui.theme.theme import Theme
from app.ui.theme.typography import Typography


class ButtonTestWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • GlassButton Test"
        )

        self.resize(
            720,
            420,
        )

        self._build_ui()

    def _build_ui(self):
        central = QWidget()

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
            Spacing.XXXL
        )

        # =====================================================
        # HEADER
        # =====================================================

        title = QLabel(
            "GlassButton"
        )

        title.setFont(
            Typography.display()
        )

        title.setStyleSheet(
            f"""
            color: {Colors.TEXT_PRIMARY};
            """
        )

        subtitle = QLabel(
            "Prueba del sistema de interacción visual"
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
        # BUTTONS
        # =====================================================

        buttons_layout = QHBoxLayout()

        buttons_layout.setSpacing(
            Spacing.LG
        )

        primary = GlassButton(
            "Guardar",
            variant=GlassButton.PRIMARY,
        )

        secondary = GlassButton(
            "Editar",
            variant=GlassButton.SECONDARY,
        )

        ghost = GlassButton(
            "Cancelar",
            variant=GlassButton.GHOST,
        )

        buttons_layout.addWidget(
            primary
        )

        buttons_layout.addWidget(
            secondary
        )

        buttons_layout.addWidget(
            ghost
        )

        buttons_layout.addStretch()

        layout.addLayout(
            buttons_layout
        )

        # =====================================================
        # STATUS
        # =====================================================

        status = QLabel(
            "Pasa el cursor sobre los botones y haz click."
        )

        status.setFont(
            Typography.small()
        )

        status.setStyleSheet(
            f"""
            color: {Colors.TEXT_MUTED};
            """
        )

        layout.addWidget(
            status
        )

        layout.addStretch()

        # =====================================================
        # TEST ACTION
        # =====================================================

        primary.clicked.connect(
            lambda: status.setText(
                "✓ Guardar presionado"
            )
        )

        secondary.clicked.connect(
            lambda: status.setText(
                "✓ Editar presionado"
            )
        )

        ghost.clicked.connect(
            lambda: status.setText(
                "✓ Cancelar presionado"
            )
        )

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

    window = ButtonTestWindow()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()