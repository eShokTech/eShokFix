import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_header import GlassHeader


class HeaderTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix - Header Lab"
        )

        self.resize(
            1280,
            720,
        )

        canvas = AppCanvas(self)

        layout = QVBoxLayout(canvas)

        layout.setContentsMargins(
            42,
            32,
            42,
            42,
        )

        layout.setSpacing(18)

        header = GlassHeader(
            canvas
        )

        title = QLabel(
            "Espacio de trabajo"
        )

        title.setStyleSheet(
            """
            QLabel {
                color: #292532;
                background: transparent;
                font-family: "Segoe UI";
                font-size: 28px;
                font-weight: 700;
            }
            """
        )

        subtitle = QLabel(
            "Así se sentirá la navegación de eShokFix."
        )

        subtitle.setStyleSheet(
            """
            QLabel {
                color: #6F6879;
                background: transparent;
                font-family: "Segoe UI";
                font-size: 12px;
                font-weight: 400;
            }
            """
        )

        content = QWidget()

        content.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        content_layout = QVBoxLayout(
            content
        )

        content_layout.setContentsMargins(
            4,
            26,
            4,
            0,
        )

        content_layout.setSpacing(6)

        content_layout.addWidget(
            title
        )

        content_layout.addWidget(
            subtitle
        )

        content_layout.addStretch()

        layout.addWidget(
            header,
            0,
        )

        layout.addWidget(
            content,
            1,
        )

        self.canvas = canvas


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = HeaderTest()

    window.show()

    sys.exit(
        app.exec()
    )