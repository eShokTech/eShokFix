import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.glass_selection import (
    GlassCheckBox,
    GlassRadioButton,
    GlassToggle,
)


class SelectionTestWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • Selection Controls"
        )

        self.resize(
            760,
            560,
        )

        self.setStyleSheet(
            """
            QMainWindow {
                background: #F8F7FA;
            }

            QLabel {
                color: #292532;
            }

            QFrame#section {
                background: rgba(255, 255, 255, 210);
                border: 1px solid rgba(218, 210, 224, 190);
                border-radius: 18px;
            }
            """
        )

        root = QWidget()

        root_layout = QVBoxLayout(
            root
        )

        root_layout.setContentsMargins(
            36,
            30,
            36,
            30,
        )

        root_layout.setSpacing(
            22
        )

        title = QLabel(
            "Checkbox / Radio / Toggle"
        )

        title.setStyleSheet(
            """
            font-size: 24px;
            font-weight: 600;
            color: #4C3A5B;
            """
        )

        subtitle = QLabel(
            "Laboratorio visual aislado"
        )

        subtitle.setStyleSheet(
            """
            font-size: 13px;
            color: #958E9F;
            """
        )

        root_layout.addWidget(
            title
        )

        root_layout.addWidget(
            subtitle
        )

        root_layout.addWidget(
            self._checkbox_section()
        )

        root_layout.addWidget(
            self._radio_section()
        )

        root_layout.addWidget(
            self._toggle_section()
        )

        root_layout.addStretch()

        self.setCentralWidget(
            root
        )

    def _section(
        self,
        title_text,
    ):
        frame = QFrame()

        frame.setObjectName(
            "section"
        )

        layout = QVBoxLayout(
            frame
        )

        layout.setContentsMargins(
            22,
            18,
            22,
            18,
        )

        layout.setSpacing(
            12
        )

        title = QLabel(
            title_text
        )

        title.setStyleSheet(
            """
            font-size: 15px;
            font-weight: 600;
            color: #4C3A5B;
            """
        )

        layout.addWidget(
            title
        )

        return frame, layout

    def _checkbox_section(self):
        frame, layout = self._section(
            "Checkbox"
        )

        normal = GlassCheckBox(
            "Aceptar diagnóstico"
        )

        checked = GlassCheckBox(
            "Guardar evidencia"
        )

        checked.setChecked(
            True
        )

        disabled = GlassCheckBox(
            "Opción deshabilitada"
        )

        disabled.setChecked(
            True
        )

        disabled.setEnabled(
            False
        )

        layout.addWidget(
            normal
        )

        layout.addWidget(
            checked
        )

        layout.addWidget(
            disabled
        )

        return frame

    def _radio_section(self):
        frame, layout = self._section(
            "Radio"
        )

        radio_1 = GlassRadioButton(
            "Efectivo"
        )

        radio_2 = GlassRadioButton(
            "Transferencia"
        )

        radio_3 = GlassRadioButton(
            "Tarjeta"
        )

        radio_1.setChecked(
            True
        )

        layout.addWidget(
            radio_1
        )

        layout.addWidget(
            radio_2
        )

        layout.addWidget(
            radio_3
        )

        return frame

    def _toggle_section(self):
        frame, layout = self._section(
            "Toggle"
        )

        row = QHBoxLayout()

        row.setSpacing(
            28
        )

        toggle_1 = GlassToggle(
            "Wi-Fi"
        )

        toggle_2 = GlassToggle(
            "Bluetooth"
        )

        toggle_3 = GlassToggle(
            "Notificaciones"
        )

        toggle_1.setChecked(
            True
        )

        toggle_3.setEnabled(
            False
        )

        row.addWidget(
            toggle_1
        )

        row.addWidget(
            toggle_2
        )

        row.addWidget(
            toggle_3
        )

        row.addStretch()

        layout.addLayout(
            row
        )

        return frame


def main():
    app = QApplication(
        sys.argv
    )

    window = SelectionTestWindow()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()