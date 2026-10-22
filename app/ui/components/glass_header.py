from math import cos, pi, sin

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    Property,
    QPropertyAnimation,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.glass_nav_item import GlassNavItem
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_notification_button import GlassNotificationButton
from app.ui.components.search_control import SearchControl


class SettingsButton(QPushButton):
    """
    Pure vector settings control.

    The widget itself is completely transparent.
    Only the gear vector is painted.
    """

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self._rotation = 0.0
        self._hover_progress = 0.0

        self.setFixedSize(
            40,
            40,
        )

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        self.setMouseTracking(
            True
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setStyleSheet(
            """
            QPushButton {
                background: transparent;
                border: none;
                padding: 0;
                margin: 0;
            }

            QPushButton:hover {
                background: transparent;
                border: none;
            }

            QPushButton:pressed {
                background: transparent;
                border: none;
            }
            """
        )

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
        )

        self._hover_animation.setDuration(
            260
        )

        self._hover_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._rotation_animation = QPropertyAnimation(
            self,
            b"rotation",
        )

        self._rotation_animation.setDuration(
            300
        )

        self._rotation_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._click_animation = QPropertyAnimation(
            self,
            b"rotation",
        )

        self._click_animation.setDuration(
            560
        )

        self._click_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

    # =========================================================
    # PROPERTIES
    # =========================================================

    def get_rotation(
        self,
    ):
        return self._rotation

    def set_rotation(
        self,
        value,
    ):
        self._rotation = float(value)
        self.update()

    rotation = Property(
        float,
        get_rotation,
        set_rotation,
    )

    def get_hover_progress(
        self,
    ):
        return self._hover_progress

    def set_hover_progress(
        self,
        value,
    ):
        self._hover_progress = float(value)
        self.update()

    hoverProgress = Property(
        float,
        get_hover_progress,
        set_hover_progress,
    )

    # =========================================================
    # MOUSE
    # =========================================================

    def enterEvent(
        self,
        event,
    ):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(
            1.0
        )

        self._hover_animation.start()

        self._rotation_animation.stop()

        self._rotation_animation.setStartValue(
            self._rotation
        )

        self._rotation_animation.setEndValue(
            self._rotation + 42
        )

        self._rotation_animation.start()

        super().enterEvent(
            event
        )

    def leaveEvent(
        self,
        event,
    ):
        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(
            0.0
        )

        self._hover_animation.start()

        super().leaveEvent(
            event
        )

    def mousePressEvent(
        self,
        event,
    ):
        if event.button() == Qt.MouseButton.LeftButton:
            self._click_animation.stop()

            self._click_animation.setStartValue(
                self._rotation
            )

            self._click_animation.setEndValue(
                self._rotation + 360
            )

            self._click_animation.start()

        super().mousePressEvent(
            event
        )

    # =========================================================
    # GEAR GEOMETRY
    # =========================================================

    def _gear_path(
        self,
        center,
        outer_radius,
        inner_radius,
        teeth=8,
    ):
        path = QPainterPath()

        points = teeth * 4

        for index in range(points):
            angle = (
                index
                * (2.0 * pi / points)
                - pi / 2.0
            )

            section = index % 4

            if section in (0, 1):
                radius = outer_radius
            else:
                radius = inner_radius

            point = QPointF(
                center.x()
                + cos(angle) * radius,
                center.y()
                + sin(angle) * radius,
            )

            if index == 0:
                path.moveTo(
                    point
                )
            else:
                path.lineTo(
                    point
                )

        path.closeSubpath()

        return path

    # =========================================================
    # PAINTING
    # =========================================================

    def paintEvent(
        self,
        event,
    ):
        del event

        painter = QPainter(
            self
        )

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        center = QPointF(
            self.width() / 2.0,
            self.height() / 2.0,
        )

        painter.translate(
            center
        )

        painter.rotate(
            self._rotation
        )

        painter.translate(
            -center
        )

        hover = self._hover_progress

        if hover > 0.0:
            painter.setPen(
                Qt.PenStyle.NoPen
            )

            painter.setBrush(
                QColor(
                    147,
                    103,
                    207,
                    int(
                        18 * hover
                    ),
                )
            )

            painter.drawEllipse(
                center,
                17,
                17,
            )

        gear = self._gear_path(
            center,
            10.5,
            8.1,
            teeth=8,
        )

        gear_color = QColor(
            99,
            63,
            160,
            int(
                220
                + 35 * hover
            ),
        )

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setBrush(
            gear_color
        )

        painter.drawPath(
            gear
        )

        painter.setBrush(
            QColor(
                246,
                244,
                249,
                255,
            )
        )

        painter.drawEllipse(
            center,
            3.4,
            3.4,
        )

        painter.setPen(
            QColor(
                255,
                255,
                255,
                int(
                    120
                    + 70 * hover
                ),
            )
        )

        painter.setBrush(
            Qt.BrushStyle.NoBrush
        )

        painter.drawEllipse(
            center,
            5.0,
            5.0,
        )

        painter.end()


class GlassHeader(QWidget):
    """
    Floating navigation layer for eShokFix.

    Layout:

        eShokFix      Inicio | Servicios | POS | Emme/Search      ⚙ Usuario

    The navigation/search group is mathematically centered
    relative to the complete header.

    Internal navigation indices remain compatible with MainWindow:

        0 = Inicio
        1 = Clientes
        2 = Servicios
        3 = Inventario
        4 = Caja / POS
        5 = Reportes
    """

    def __init__(
        self,
        parent=None,
    ):
        super().__init__(parent)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setMinimumHeight(
            72
        )

        self._build_ui()

    def _build_ui(
        self,
    ):
        # =====================================================
        # ROOT
        #
        # LEFT          CENTER                    RIGHT
        # Brand         Navigation + Emme         User
        #
        # The side zones expand equally, keeping the center
        # group mathematically centered.
        # =====================================================

        root = QHBoxLayout(
            self
        )

        root.setContentsMargins(
            18,
            8,
            18,
            8,
        )

        root.setSpacing(
            0
        )

        # =====================================================
        # LEFT ZONE
        # =====================================================

        left_zone = QWidget(
            self
        )

        left_zone.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        left_layout = QHBoxLayout(
            left_zone
        )

        left_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        left_layout.setSpacing(
            0
        )

        brand = QWidget(
            left_zone
        )

        brand.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        brand_layout = QHBoxLayout(
            brand
        )

        brand_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        brand_layout.setSpacing(
            0
        )

        brand_text = QVBoxLayout()

        brand_text.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        brand_text.setSpacing(
            0
        )

        name = QLabel(
            "eShokFix"
        )

        name.setStyleSheet(
            """
            QLabel {
                color: #292532;
                background: transparent;
                font-family: "Segoe UI";
                font-size: 19px;
                font-weight: 700;
                letter-spacing: 0.2px;
            }
            """
        )

        caption = QLabel(
            "Taller inteligente"
        )

        caption.setStyleSheet(
            """
            QLabel {
                color: #958E9F;
                background: transparent;
                font-family: "Segoe UI";
                font-size: 9px;
                font-weight: 500;
            }
            """
        )

        brand_text.addWidget(
            name
        )

        brand_text.addWidget(
            caption
        )

        brand_layout.addLayout(
            brand_text
        )

        left_layout.addWidget(
            brand,
            0,
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignVCenter,
        )

        # =====================================================
        # CENTER ZONE
        # =====================================================

        center_zone = QWidget(
            self
        )

        center_zone.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        center_layout = QHBoxLayout(
            center_zone
        )

        center_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        center_layout.setSpacing(
            8
        )

        # =====================================================
        # NAVIGATION
        # =====================================================

        navigation = QWidget(
            center_zone
        )

        navigation.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        nav_layout = QHBoxLayout(
            navigation
        )

        nav_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        nav_layout.setSpacing(
            3
        )

        items = [
            ("Inicio", True, True),
            ("Clientes", False, False),
            ("Servicios", False, True),
            ("Inventario", False, False),
            ("POS", False, True),
            ("Reportes", False, False),
        ]

        self.nav_items = []

        for text, active, visible in items:
            item = GlassNavItem(
                text,
                navigation,
                active=active,
            )

            item.setMinimumWidth(
                78
            )

            item.setMinimumHeight(
                38
            )

            self.nav_items.append(
                item
            )

            if visible:
                nav_layout.addWidget(
                    item,
                    0,
                    Qt.AlignmentFlag.AlignVCenter,
                )
            else:
                item.hide()

        center_layout.addWidget(
            navigation,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        # =====================================================
        # GLOBAL EMME + SEARCH
        #
        # This is the main eShokFix search.
        # It belongs to navigation, not Services.
        # =====================================================

        search = SearchControl(
            center_zone
        )

        search.setFixedWidth(
            300
        )

        search.setFixedHeight(
            42
        )

        search.search_input().setPlaceholderText(
            "⌕   Buscar en eShokFix..."
        )

        center_layout.addWidget(
            search,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        # =====================================================
        # RIGHT ZONE
        # =====================================================

        right_zone = QWidget(
            self
        )

        right_zone.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        right_layout = QHBoxLayout(
            right_zone
        )

        right_layout.setContentsMargins(
            0,
            0,
            18,
            0,
        )

        right_layout.setSpacing(
            8
        )

        # -----------------------------------------------------
        # NOTIFICATIONS
        # -----------------------------------------------------

        self.notification_button = GlassNotificationButton(
            right_zone
        )

        right_layout.addWidget(
            self.notification_button,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        # -----------------------------------------------------
        # CORTE
        #
        # Corte is a global administrative action. It does not
        # belong to POS Normal or POS Técnico.
        # -----------------------------------------------------

        self.cut_button = GlassButton(
            "Corte",
            right_zone,
            variant=GlassButton.SECONDARY,
        )

        self.cut_button.setFixedHeight(38)
        self.cut_button.setMinimumWidth(72)
        self.cut_button.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        right_layout.addWidget(
            self.cut_button,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        # -----------------------------------------------------
        # SETTINGS
        # -----------------------------------------------------

        self.settings_button = SettingsButton(
            right_zone
        )

        self.settings_button.setToolTip("Configuración")
        right_layout.addWidget(
            self.settings_button,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        # -----------------------------------------------------
        # USER
        # -----------------------------------------------------

        user = QWidget(
            right_zone
        )

        user.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        user_layout = QHBoxLayout(
            user
        )

        user_layout.setContentsMargins(
            8,
            0,
            0,
            0,
        )

        user_layout.setSpacing(
            8
        )

        avatar = QPushButton(
            "A",
            user,
        )
        self.avatar_button = avatar
        avatar.setObjectName("accountAvatarButton")
        avatar.setAccessibleName("Opciones de cuenta")
        avatar.setToolTip("Opciones de cuenta")
        avatar.setCursor(Qt.CursorShape.PointingHandCursor)
        avatar.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        avatar.setFixedSize(34, 34)
        avatar.setStyleSheet(
            """
            QPushButton#accountAvatarButton {
                background: rgba(147, 103, 207, 48);
                color: #633FA0;
                border: 1px solid rgba(147, 103, 207, 100);
                border-radius: 17px;
                min-width: 34px;
                max-width: 34px;
                min-height: 34px;
                max-height: 34px;
                padding: 0;
                margin: 0;
                font-family: "Segoe UI";
                font-size: 12px;
                font-weight: 700;
            }
            QPushButton#accountAvatarButton:hover {
                background: rgba(147, 103, 207, 82);
                border: 1px solid rgba(124, 92, 230, 190);
            }
            QPushButton#accountAvatarButton:pressed {
                background: rgba(99, 63, 160, 100);
                color: #FFFFFF;
                border: 1px solid rgba(99, 63, 160, 220);
            }
            QPushButton#accountAvatarButton:focus {
                outline: none;
            }
            """
        )

        user_info = QVBoxLayout()

        user_info.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        user_info.setSpacing(
            0
        )

        user_name = QLabel(
            "Usuario"
        )
        self.user_name_label = user_name

        user_name.setStyleSheet(
            """
            QLabel {
                color: #292532;
                background: transparent;
                font-family: "Segoe UI";
                font-size: 11px;
                font-weight: 600;
            }
            """
        )

        user_role = QLabel(
            "Administrador"
        )
        self.user_role_label = user_role

        user_role.setStyleSheet(
            """
            QLabel {
                color: #958E9F;
                background: transparent;
                font-family: "Segoe UI";
                font-size: 9px;
                font-weight: 500;
            }
            """
        )

        user_info.addWidget(
            user_name
        )

        user_info.addWidget(
            user_role
        )

        user_layout.addLayout(
            user_info
        )

        user_layout.addWidget(
            avatar
        )

        right_layout.addWidget(
            user
        )

        # =====================================================
        # FINAL DISTRIBUTION
        # =====================================================

        left_layout.setAlignment(
            Qt.AlignmentFlag.AlignLeft
            | Qt.AlignmentFlag.AlignVCenter
        )

        right_layout.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter
        )

        root.addWidget(
            left_zone,
            1,
        )

        root.addWidget(
            center_zone,
            0,
            Qt.AlignmentFlag.AlignCenter,
        )

        root.addWidget(
            right_zone,
            1,
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignVCenter,
        )

    def set_user_identity(self, user):
        user = user or {}
        username = str(user.get("username") or "Usuario")
        role = str(user.get("role") or "USER").upper()
        role_labels = {
            "ADMIN": "Administrador",
            "CAJERO": "Cajero",
            "TECNICO": "Técnico",
            "USER": "Personalizado",
        }
        self.user_name_label.setText(username)
        self.user_role_label.setText(role_labels.get(role, role.title()))
        self.avatar_button.setText((username.strip()[:1] or "U").upper())
