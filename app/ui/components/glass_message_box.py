from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
)

from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_dialog import GlassDialog


class GlassMessageBox(GlassDialog):
    """Mensaje modal Glass para avisos, errores, información y confirmaciones."""

    def __init__(self, title, message, buttons, parent=None):
        super().__init__(
            parent=parent,
            title=title,
            window_controls=False,
        )

        self.setWindowTitle(str(title))
        self.setMinimumSize(430, 220)
        self.resize(500, 270)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(34, 30, 34, 30)
        layout.setSpacing(18)

        title_label = QLabel(str(title))
        title_label.setObjectName("messageTitle")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setWordWrap(True)
        layout.addWidget(title_label)

        message_label = QLabel(str(message))
        message_label.setObjectName("messageText")
        message_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        message_label.setWordWrap(True)
        layout.addWidget(message_label, 1)

        button_row = QHBoxLayout()
        button_row.setSpacing(10)

        self._standard_result = None

        message_buttons = []

        for standard_button in buttons:
            label, variant = self._button_config(standard_button)
            button = GlassButton(label, variant=variant)
            button.setMinimumWidth(118)
            button.setMinimumHeight(44)
            button.clicked.connect(
                lambda checked=False, value=standard_button: self._finish(value)
            )
            message_buttons.append(button)

        if len(message_buttons) == 1:
            button_row.addStretch(1)
            button_row.addWidget(message_buttons[0])
            button_row.addStretch(1)

        elif len(message_buttons) == 2:
            button_row.addWidget(message_buttons[0])
            button_row.addStretch(1)
            button_row.addWidget(message_buttons[1])

        else:
            button_row.addWidget(message_buttons[0])
            button_row.addStretch(1)

            for button in message_buttons[1:-1]:
                button_row.addWidget(button)

            button_row.addStretch(1)
            button_row.addWidget(message_buttons[-1])

        layout.addLayout(button_row)

        self.setStyleSheet(
            """
            #messageTitle {
                color: #292631;
                font-size: 20px;
                font-weight: 800;
            }

            #messageText {
                color: #66606F;
                font-size: 13px;
            }
            """
        )

    @staticmethod
    def _button_config(button):
        from PySide6.QtWidgets import QMessageBox

        if button == QMessageBox.Yes:
            return "Sí", GlassButton.PRIMARY
        if button == QMessageBox.No:
            return "No", GlassButton.SECONDARY
        if button == QMessageBox.Ok:
            return "Aceptar", GlassButton.PRIMARY
        if button == QMessageBox.Cancel:
            return "Cancelar", GlassButton.SECONDARY
        if button == QMessageBox.Save:
            return "Guardar", GlassButton.PRIMARY
        return str(button), GlassButton.SECONDARY

    def _finish(self, result):
        self._standard_result = result
        self.accept()

    def _center_on_parent_or_screen(self):
        if self.parentWidget() is not None:
            parent_window = self.parentWidget().window()
            center = parent_window.frameGeometry().center()
            frame = self.frameGeometry()
            frame.moveCenter(center)
            self.move(frame.topLeft())
            return

        screen = QGuiApplication.primaryScreen()

        if screen is not None:
            available = screen.availableGeometry()
            frame = self.frameGeometry()
            frame.moveCenter(available.center())
            self.move(frame.topLeft())

    @classmethod
    def _show(cls, parent, title, message, buttons):
        dialog = cls(title, message, buttons, parent=parent)
        dialog._center_on_parent_or_screen()
        dialog.exec()
        return dialog._standard_result

    @classmethod
    def information(cls, parent, title, message):
        from PySide6.QtWidgets import QMessageBox
        return cls._show(parent, title, message, [QMessageBox.Ok])

    @classmethod
    def warning(cls, parent, title, message):
        from PySide6.QtWidgets import QMessageBox
        return cls._show(parent, title, message, [QMessageBox.Ok])

    @classmethod
    def critical(cls, parent, title, message):
        from PySide6.QtWidgets import QMessageBox
        return cls._show(parent, title, message, [QMessageBox.Ok])

    @classmethod
    def question(
        cls,
        parent,
        title,
        message,
        buttons,
        defaultButton=None,
    ):
        dialog = cls(
            title,
            message,
            cls._ordered_buttons(buttons, defaultButton),
            parent=parent,
        )
        dialog._center_on_parent_or_screen()
        dialog.exec()
        return dialog._standard_result

    @staticmethod
    def _ordered_buttons(buttons, default_button):
        from PySide6.QtWidgets import QMessageBox

        order = [
            QMessageBox.Yes,
            QMessageBox.No,
            QMessageBox.Ok,
            QMessageBox.Cancel,
            QMessageBox.Save,
        ]

        selected = [
            button for button in order
            if buttons & button
        ]

        if not selected and default_button is not None:
            selected = [default_button]

        return selected
