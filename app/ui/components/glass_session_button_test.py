import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget, QLabel

from app.ui.components.glass_session_button import GlassSessionButton


class GlassSessionButtonTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("eShokFix • GlassSessionButton Lab")
        self.resize(520, 360)

        self.setStyleSheet(
            """
            QWidget {
                background: #F7F4FB;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(18)

        title = QLabel("GlassSessionButton")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            """
            QLabel {
                color: #633FA0;
                font-size: 20px;
                font-weight: 600;
                background: transparent;
            }
            """
        )

        subtitle = QLabel("Hover • Press • Click")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet(
            """
            QLabel {
                color: rgba(99, 63, 160, 150);
                font-size: 12px;
                background: transparent;
            }
            """
        )

        self.session_button = GlassSessionButton()

        button_container = QWidget()
        button_container.setStyleSheet("background: transparent;")

        button_layout = QVBoxLayout(button_container)
        button_layout.setContentsMargins(0, 10, 0, 10)
        button_layout.setAlignment(Qt.AlignCenter)
        button_layout.addWidget(self.session_button)

        self.status = QLabel("Sesión")
        self.status.setAlignment(Qt.AlignCenter)
        self.status.setStyleSheet(
            """
            QLabel {
                color: rgba(99, 63, 160, 180);
                font-size: 13px;
                background: transparent;
            }
            """
        )

        self.session_button.clicked.connect(self._on_clicked)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch()
        layout.addWidget(button_container)
        layout.addWidget(self.status)
        layout.addStretch()

    def _on_clicked(self):
        self.status.setText("Sesión seleccionada")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = GlassSessionButtonTest()
    window.show()

    sys.exit(app.exec())