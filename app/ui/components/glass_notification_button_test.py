import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_notification_button import (
    GlassNotificationButton,
)


class GlassNotificationButtonTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix - Glass Notification Button"
        )

        self.resize(
            760,
            520,
        )

        self._build_ui()

    def _build_ui(self):
        canvas = AppCanvas(
            self
        )

        layout = QVBoxLayout(
            canvas
        )

        layout.setContentsMargins(
            36,
            36,
            36,
            36,
        )

        layout.setSpacing(
            20
        )

        title = QLabel(
            "Glass Notification Button"
        )

        title.setStyleSheet(
            """
            QLabel {
                background: transparent;
                color: #292532;
                font-family: "Segoe UI";
                font-size: 24px;
                font-weight: 700;
            }
            """
        )

        subtitle = QLabel(
            "Estado Glass de notificaciones pendientes."
        )

        subtitle.setStyleSheet(
            """
            QLabel {
                background: transparent;
                color: #6F6879;
                font-family: "Segoe UI";
                font-size: 12px;
            }
            """
        )

        layout.addWidget(
            title
        )

        layout.addWidget(
            subtitle
        )

        layout.addSpacing(
            18
        )

        row = QHBoxLayout()

        row.setSpacing(
            28
        )

        states = [
            (
                "0",
                0,
            ),
            (
                "1",
                1,
            ),
            (
                "3",
                3,
            ),
            (
                "12",
                12,
            ),
        ]

        for label_text, count in states:
            column = QVBoxLayout()

            column.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            label = QLabel(
                f"{label_text} sin leer"
            )

            label.setStyleSheet(
                """
                QLabel {
                    background: transparent;
                    color: #6F6879;
                    font-family: "Segoe UI";
                    font-size: 11px;
                }
                """
            )

            button = GlassNotificationButton(
                canvas
            )

            button.set_unread_count(
                count
            )

            column.addWidget(
                button,
                0,
                Qt.AlignmentFlag.AlignCenter,
            )

            column.addSpacing(
                8
            )

            column.addWidget(
                label,
                0,
                Qt.AlignmentFlag.AlignCenter,
            )

            row.addLayout(
                column
            )

        layout.addLayout(
            row
        )

        layout.addStretch(
            1
        )


if __name__ == "__main__":
    app = QApplication(
        sys.argv
    )

    window = GlassNotificationButtonTest()

    window.show()

    sys.exit(
        app.exec()
    )