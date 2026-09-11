import sys

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_menu import GlassMenu


class GlassMenuTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("eShokFix • Glass Menu Lab")
        self.resize(900, 620)

        root = AppCanvas(self)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(58, 48, 58, 52)
        layout.setSpacing(18)

        card = GlassCard(tint="soft", radius=26, shadow=True)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(32, 28, 32, 28)
        card_layout.setSpacing(14)

        eyebrow = QLabel("ETAPA 14")
        eyebrow.setStyleSheet("""
            QLabel {
                color: #8B58C7;
                font-size: 11px;
                font-weight: 700;
                letter-spacing: 1px;
            }
        """)

        title = QLabel("Menús y contexto")
        title.setStyleSheet("""
            QLabel {
                color: #34263D;
                font-size: 25px;
                font-weight: 700;
            }
        """)

        description = QLabel(
            "Menú principal, menú contextual, estados activos y submenús."
        )
        description.setWordWrap(True)
        description.setStyleSheet("""
            QLabel {
                color: #75697D;
                font-size: 13px;
            }
        """)

        card_layout.addWidget(eyebrow)
        card_layout.addWidget(title)
        card_layout.addWidget(description)

        buttons = QVBoxLayout()
        buttons.setSpacing(10)

        open_menu = GlassButton(
            "ABRIR MENÚ",
            variant=GlassButton.PRIMARY,
        )

        context_menu = GlassButton(
            "MENÚ CONTEXTUAL",
            variant=GlassButton.SECONDARY,
        )

        buttons.addWidget(open_menu)
        buttons.addWidget(context_menu)

        card_layout.addSpacing(8)
        card_layout.addLayout(buttons)
        card_layout.addStretch()

        layout.addWidget(card)
        layout.addStretch()

        self.menu = self._build_menu()
        self.context_menu = self._build_context_menu()

        open_menu.clicked.connect(self._open_menu)
        context_menu.clicked.connect(self._open_context_menu)

    def _build_menu(self):
        menu = GlassMenu(self)

        menu.addGlassAction("Nuevo expediente")
        menu.addGlassAction("Abrir expediente")

        menu.addSeparator()

        menu.addGlassAction("Mostrar información")

        selectable = menu.addGlassAction(
            "Opción seleccionable",
            checkable=True,
        )
        selectable.setChecked(True)

        menu.addSeparator()

        disabled = menu.addGlassAction("Acción deshabilitada")
        disabled.setEnabled(False)

        submenu = menu.addGlassSubMenu("Más opciones")

        submenu.addGlassAction("Editar")
        submenu.addGlassAction("Duplicar")

        submenu.addSeparator()

        submenu.addGlassAction("Eliminar")

        return menu

    def _build_context_menu(self):
        menu = GlassMenu(self)

        menu.addGlassAction("Copiar")
        menu.addGlassAction("Editar")

        menu.addSeparator()

        menu.addGlassAction("Inspeccionar")
        menu.addGlassAction("Eliminar")

        return menu

    def _open_menu(self):
        button = self.sender()

        if button is None:
            return

        position = button.mapToGlobal(
            QPoint(0, button.height() + 8)
        )

        self.menu.exec(position)

    def _open_context_menu(self):
        button = self.sender()

        if button is None:
            return

        position = button.mapToGlobal(
            QPoint(0, button.height() + 8)
        )

        self.context_menu.exec(position)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = GlassMenuTest()
    window.show()

    sys.exit(app.exec())