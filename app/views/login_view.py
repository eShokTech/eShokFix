from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import (
    QColor,
    QImage,
    QPainter,
    QPainterPath,
    QPixmap,
)
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QToolButton,
    QVBoxLayout,
)

from app.services.auth_service import authenticate
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_input import GlassInput
from app.ui.components.glass_dialog import GlassDialog


class EyeButton(QToolButton):
    """
    Botón visual para mostrar/ocultar contraseña.

    El icono se dibuja directamente con QPainter
    para mantener el estilo UIGlass.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setFixedSize(42, 42)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setCheckable(True)
        self.setToolTip("Mostrar contraseña")

        self.setStyleSheet(
            """
            QToolButton {
                background: transparent;
                border: none;
                border-radius: 10px;
            }

            QToolButton:hover {
                background: rgba(139, 88, 199, 28);
            }

            QToolButton:pressed {
                background: rgba(139, 88, 199, 48);
            }

            QToolButton:checked {
                background: rgba(139, 88, 199, 22);
            }

            QToolButton:checked:hover {
                background: rgba(139, 88, 199, 34);
            }
            """
        )

        self.toggled.connect(self._update_tooltip)

    def _update_tooltip(self, checked):
        if checked:
            self.setToolTip("Ocultar contraseña")
        else:
            self.setToolTip("Mostrar contraseña")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        rect = self.rect().adjusted(
            9,
            9,
            -9,
            -9,
        )

        center = rect.center()

        eye_path = QPainterPath()

        eye_path.moveTo(
            rect.left(),
            center.y(),
        )

        eye_path.cubicTo(
            rect.left() + rect.width() * 0.24,
            rect.top(),
            rect.right() - rect.width() * 0.24,
            rect.top(),
            rect.right(),
            center.y(),
        )

        eye_path.cubicTo(
            rect.right() - rect.width() * 0.24,
            rect.bottom(),
            rect.left() + rect.width() * 0.24,
            rect.bottom(),
            rect.left(),
            center.y(),
        )

        pen = painter.pen()
        pen.setColor(
            QColor(
                112,
                66,
                168,
                210,
            )
        )
        pen.setWidthF(1.8)
        pen.setCapStyle(
            Qt.PenCapStyle.RoundCap
        )
        pen.setJoinStyle(
            Qt.PenJoinStyle.RoundJoin
        )

        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        # =====================================================
        # CONTRASEÑA VISIBLE -> OJO ABIERTO
        # =====================================================

        if self.isChecked():
            painter.drawPath(eye_path)

            pupil_radius = 3.2

            painter.setBrush(
                QColor(
                    112,
                    66,
                    168,
                    220,
                )
            )

            painter.drawEllipse(
                center,
                pupil_radius,
                pupil_radius,
            )

        # =====================================================
        # CONTRASEÑA OCULTA -> OJO TACHADO
        # =====================================================

        else:
            painter.drawPath(eye_path)

            pupil_radius = 3.2

            painter.setBrush(
                QColor(
                    112,
                    66,
                    168,
                    220,
                )
            )

            painter.drawEllipse(
                center,
                pupil_radius,
                pupil_radius,
            )

            slash_pen = painter.pen()

            slash_pen.setColor(
                QColor(
                    112,
                    66,
                    168,
                    220,
                )
            )

            slash_pen.setWidthF(1.8)

            slash_pen.setCapStyle(
                Qt.PenCapStyle.RoundCap
            )

            painter.setPen(slash_pen)

            painter.drawLine(
                rect.left() - 1,
                rect.bottom() + 1,
                rect.right() + 1,
                rect.top() - 1,
            )

        painter.end()


class LoginDialog(GlassDialog):
    """
    Ventana de inicio de sesión de eShokFix.
    """

    def __init__(self, parent=None):
        super().__init__(parent, title="Iniciar sesión", window_controls=True)

        self.authenticated_user = None

        self.setWindowTitle(
            "Iniciar sesión - eShokFix"
        )

        self.setFixedSize(
            430,
            500,
        )

        self.setModal(True)

        self.setup_ui()

    def _load_large_logo(self):
        """
        Carga el logo real de eShokFix y elimina
        automáticamente los márgenes transparentes
        del PNG antes de mostrarlo.
        """

        logo_path = (
            Path(__file__).resolve().parents[1]
            / "assets"
            / "eShokFixLogo.png"
        )

        image = QImage(
            str(logo_path)
        )

        if image.isNull():
            return QPixmap()

        image = image.convertToFormat(
            QImage.Format.Format_ARGB32
        )

        width = image.width()
        height = image.height()

        min_x = width
        min_y = height
        max_x = -1
        max_y = -1

        for y in range(height):
            for x in range(width):
                alpha = (
                    image.pixelColor(
                        x,
                        y,
                    ).alpha()
                )

                if alpha > 12:
                    min_x = min(
                        min_x,
                        x,
                    )
                    min_y = min(
                        min_y,
                        y,
                    )
                    max_x = max(
                        max_x,
                        x,
                    )
                    max_y = max(
                        max_y,
                        y,
                    )

        if max_x < min_x or max_y < min_y:
            return QPixmap.fromImage(
                image
            )

        cropped = image.copy(
            min_x,
            min_y,
            max_x - min_x + 1,
            max_y - min_y + 1,
        )

        padding = 2

        padded = QImage(
            cropped.width() + padding * 2,
            cropped.height() + padding * 2,
            QImage.Format.Format_ARGB32,
        )

        padded.fill(
            Qt.GlobalColor.transparent
        )

        painter = QPainter(padded)

        painter.drawImage(
            padding,
            padding,
            cropped,
        )

        painter.end()

        pixmap = QPixmap.fromImage(
            padded
        )

        return pixmap.scaled(
            360,
            135,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    def setup_ui(self):
        self.setStyleSheet(
            """

            QLabel#loginLogo {
                background: transparent;
            }

            QLabel#loginTitle {
                color: #302B38;
                font-size: 21px;
                font-weight: 700;
                background: transparent;
            }

            QLabel#loginDescription {
                color: #8A8492;
                font-size: 11px;
                background: transparent;
            }

            QLabel#fieldLabel {
                color: #625C69;
                font-size: 12px;
                font-weight: 600;
                background: transparent;
            }

            QLineEdit#loginField {
                background-color: rgba(255, 255, 255, 235);
                border: 1px solid #DED9E6;
                border-radius: 11px;
                padding: 9px 12px;
                min-height: 21px;
                color: #302B38;
                font-size: 13px;
                selection-background-color: #DCC8F1;
                selection-color: #302B38;
            }

            QLineEdit#loginField:hover {
                border: 1px solid #C8B6DC;
                background-color: #FFFFFF;
            }

            QLineEdit#loginField:focus {
                border: 1px solid #9B70C7;
                background-color: #FFFFFF;
            }

            QLabel#loginError {
                color: #B54848;
                font-size: 12px;
                background: transparent;
                min-height: 18px;
            }

            QLabel#loginFooter {
                color: #AAA4B2;
                font-size: 11px;
                background: transparent;
            }
            """
        )

        layout = QVBoxLayout(
            self
        )

        layout.setContentsMargins(
            42,
            4,
            42,
            28,
        )

        layout.setSpacing(
            0
        )

        # =====================================================
        # LOGO
        # =====================================================

        self.logo = QLabel()

        logo = self.logo

        logo.setObjectName(
            "loginLogo"
        )

        logo.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        logo.setPixmap(
            self._load_large_logo()
        )

        logo.setFixedHeight(
            145
        )

        layout.addWidget(
            logo
        )

        # =====================================================
        # CARD
        # =====================================================

        card = GlassCard(
            radius=24,
            shadow=True,
            tint="soft",
        )

        card_layout = QVBoxLayout(
            card
        )

        card_layout.setContentsMargins(
            27,
            25,
            27,
            27,
        )

        card_layout.setSpacing(
            8
        )

        # =====================================================
        # TITLE
        # =====================================================

        title = QLabel(
            "Iniciar sesión"
        )

        title.setObjectName(
            "loginTitle"
        )

        card_layout.addWidget(
            title
        )

        description = QLabel(
            "Accede al sistema de gestión de eShokFix"
        )

        description.setObjectName(
            "loginDescription"
        )

        card_layout.addWidget(
            description
        )

        card_layout.addSpacing(
            9
        )

        # =====================================================
        # USERNAME
        # =====================================================

        username_label = QLabel(
            "Usuario"
        )

        username_label.setObjectName(
            "fieldLabel"
        )

        card_layout.addWidget(
            username_label
        )

        self.username_input = GlassInput()

        self.username_input.setPlaceholderText(
            "Escribe tu usuario"
        )

        self.username_input.setClearButtonEnabled(
            True
        )

        card_layout.addWidget(
            self.username_input
        )

        card_layout.addSpacing(
            7
        )

        # =====================================================
        # PASSWORD
        # =====================================================

        password_label = QLabel(
            "Contraseña"
        )

        password_label.setObjectName(
            "fieldLabel"
        )

        card_layout.addWidget(
            password_label
        )

        password_row = QHBoxLayout()

        password_row.setSpacing(
            6
        )

        self.password_input = GlassInput()

        self.password_input.setPlaceholderText(
            "Escribe tu contraseña"
        )

        self.password_input.setEchoMode(
            QLineEdit.EchoMode.Password
        )

        self.show_password_button = EyeButton()

        self.show_password_button.toggled.connect(
            self.toggle_password_visibility
        )

        password_row.addWidget(
            self.password_input
        )

        password_row.addWidget(
            self.show_password_button
        )

        card_layout.addLayout(
            password_row
        )

        # =====================================================
        # ERROR
        # =====================================================

        self.error_label = QLabel(
            ""
        )

        self.error_label.setObjectName(
            "loginError"
        )

        self.error_label.setWordWrap(
            True
        )

        card_layout.addWidget(
            self.error_label
        )

        card_layout.addSpacing(
            8
        )

        # =====================================================
        # LOGIN BUTTON
        # =====================================================

        self.login_button = GlassButton(
            "Entrar",
            variant=GlassButton.PRIMARY,
        )

        self.login_button.setMinimumHeight(
            46
        )

        self.login_button.setDefault(
            True
        )

        self.login_button.clicked.connect(
            self.attempt_login
        )

        card_layout.addWidget(
            self.login_button
        )

        layout.addWidget(
            card
        )

        layout.addStretch(
            1
        )

        # =====================================================
        # FOOTER
        # =====================================================

        footer = QLabel(
            "eShokFix V0.1.0"
        )

        footer.setObjectName(
            "loginFooter"
        )

        footer.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(
            footer
        )

        # =====================================================
        # KEYBOARD FLOW
        # =====================================================

        self.username_input.returnPressed.connect(
            self.focus_password
        )

        self.password_input.returnPressed.connect(
            self.attempt_login
        )

        self.username_input.setFocus()

    def center_for_logo_transition(self):
        screen = self.screen()
        if screen is None:
            screen = QApplication.primaryScreen()

        if screen is None:
            return

        available = screen.availableGeometry()
        frame = self.frameGeometry()
        frame.moveCenter(available.center())
        self.move(frame.topLeft())

    def prepare_logo_transition(self):
        self.logo.setVisible(False)

    def logo_global_geometry(self):
        pixmap = self.logo.pixmap()
        if pixmap is None or pixmap.isNull():
            rect = self.logo.rect()
        else:
            size = pixmap.size()
            rect = self.logo.rect()
            x = (rect.width() - size.width()) // 2
            y = (rect.height() - size.height()) // 2
            rect = rect.adjusted(x, y, x - rect.width() + size.width(), y - rect.height() + size.height())

        top_left = self.logo.mapToGlobal(rect.topLeft())
        return rect.translated(top_left - rect.topLeft())

    def finish_logo_transition(self):
        self.logo.setVisible(True)

    def focus_password(self):
        self.password_input.setFocus()

    def toggle_password_visibility(
        self,
        checked,
    ):
        if checked:
            self.password_input.setEchoMode(
                QLineEdit.EchoMode.Normal
            )
        else:
            self.password_input.setEchoMode(
                QLineEdit.EchoMode.Password
            )

    def attempt_login(self):
        username = self.username_input.text()
        password = self.password_input.text()

        user = authenticate(
            username,
            password,
        )

        if user is None:
            self.error_label.setText(
                "Usuario o contraseña incorrectos."
            )

            self.password_input.selectAll()
            self.password_input.setFocus()

            return

        self.authenticated_user = user

        self.accept()