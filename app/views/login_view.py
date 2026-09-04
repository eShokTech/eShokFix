from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from app.services.auth_service import authenticate


class LoginDialog(QDialog):
    """Ventana de inicio de sesión de eShokFix."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.authenticated_user = None

        self.setWindowTitle("Iniciar sesión - eShokFix")
        self.setFixedSize(430, 500)

        self.setModal(True)

        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(45, 40, 45, 40)
        layout.setSpacing(14)

        logo = QLabel("eShokFix")
        logo.setObjectName("loginLogo")
        logo.setAlignment(Qt.AlignCenter)

        subtitle = QLabel("Gestión de reparaciones")
        subtitle.setObjectName("loginSubtitle")
        subtitle.setAlignment(Qt.AlignCenter)

        layout.addWidget(logo)
        layout.addWidget(subtitle)

        layout.addSpacing(25)

        card = QFrame()
        card.setObjectName("loginCard")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(25, 25, 25, 25)
        card_layout.setSpacing(10)

        title = QLabel("Iniciar sesión")
        title.setObjectName("loginTitle")

        card_layout.addWidget(title)
        card_layout.addSpacing(8)

        username_label = QLabel("Usuario")
        username_label.setObjectName("fieldLabel")

        self.username_input = QLineEdit()
        self.username_input.setPlaceholderText("Escribe tu usuario")
        self.username_input.setObjectName("loginField")
        self.username_input.setClearButtonEnabled(True)

        card_layout.addWidget(username_label)
        card_layout.addWidget(self.username_input)

        password_label = QLabel("Contraseña")
        password_label.setObjectName("fieldLabel")

        password_row = QHBoxLayout()
        password_row.setSpacing(6)

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Escribe tu contraseña")
        self.password_input.setObjectName("loginField")
        self.password_input.setEchoMode(QLineEdit.Password)

        self.show_password_button = QPushButton("Mostrar")
        self.show_password_button.setObjectName("showPasswordButton")
        self.show_password_button.setCursor(Qt.PointingHandCursor)
        self.show_password_button.setFixedWidth(75)

        self.show_password_button.clicked.connect(
            self.toggle_password_visibility
        )

        password_row.addWidget(self.password_input)
        password_row.addWidget(self.show_password_button)

        card_layout.addWidget(password_label)
        card_layout.addLayout(password_row)

        self.error_label = QLabel("")
        self.error_label.setObjectName("loginError")
        self.error_label.setWordWrap(True)

        card_layout.addWidget(self.error_label)

        card_layout.addSpacing(8)

        self.login_button = QPushButton("Entrar")
        self.login_button.setObjectName("loginButton")
        self.login_button.setCursor(Qt.PointingHandCursor)
        self.login_button.setDefault(True)

        self.login_button.clicked.connect(self.attempt_login)

        card_layout.addWidget(self.login_button)

        layout.addWidget(card)

        layout.addStretch()

        footer = QLabel("eShokFix V0.1.0")
        footer.setObjectName("loginFooter")
        footer.setAlignment(Qt.AlignCenter)

        layout.addWidget(footer)

        self.username_input.returnPressed.connect(
            self.focus_password
        )

        self.password_input.returnPressed.connect(
            self.attempt_login
        )

        self.setStyleSheet(
            """
            QDialog {
                background-color: #F7F7FA;
            }

            #loginLogo {
                color: #6C4AB6;
                font-size: 32px;
                font-weight: 700;
            }

            #loginSubtitle {
                color: #9994A5;
                font-size: 12px;
            }

            #loginCard {
                background-color: #FFFFFF;
                border: 1px solid #ECEAF0;
                border-radius: 14px;
            }

            #loginTitle {
                color: #292631;
                font-size: 20px;
                font-weight: 700;
            }

            #fieldLabel {
                color: #5F5A68;
                font-size: 12px;
                font-weight: 600;
            }

            #loginField {
                background-color: #FFFFFF;
                border: 1px solid #DCD8E5;
                border-radius: 9px;
                padding: 7px 11px;
                min-height: 18px;
                color: #292631;
                font-size: 13px;
            }

            #loginField:focus {
                border: 1px solid #6C4AB6;
            }

            #showPasswordButton {
                background-color: #F3EFFB;
                border: none;
                border-radius: 9px;
                color: #6C4AB6;
                font-size: 11px;
                font-weight: 600;
                padding: 8px;
            }

            #showPasswordButton:hover {
                background-color: #E9DFF8;
            }

            #loginButton {
                background-color: #6C4AB6;
                border: none;
                border-radius: 9px;
                color: #FFFFFF;
                font-size: 14px;
                font-weight: 600;
                padding: 8px 11px;
                min-height: 20px;
            }

            #loginButton:hover {
                background-color: #5D3FA1;
            }

            #loginButton:pressed {
                background-color: #51368D;
            }

            #loginError {
                color: #B54848;
                font-size: 12px;
                min-height: 18px;
            }

            #loginFooter {
                color: #AAA5B3;
                font-size: 11px;
            }
            """
        )

        self.username_input.setFocus()

    def focus_password(self):
        self.password_input.setFocus()

    def toggle_password_visibility(self):
        if self.password_input.echoMode() == QLineEdit.Password:
            self.password_input.setEchoMode(QLineEdit.Normal)
            self.show_password_button.setText("Ocultar")
        else:
            self.password_input.setEchoMode(QLineEdit.Password)
            self.show_password_button.setText("Mostrar")

    def attempt_login(self):
        username = self.username_input.text()
        password = self.password_input.text()

        user = authenticate(username, password)

        if user is None:
            self.error_label.setText(
                "Usuario o contraseña incorrectos."
            )
            self.password_input.selectAll()
            self.password_input.setFocus()
            return

        self.authenticated_user = user
        self.accept()