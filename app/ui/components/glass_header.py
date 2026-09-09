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
    QFont,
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

    # ---------------------------------------------------------
    # Properties
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Mouse
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Gear geometry
    # ---------------------------------------------------------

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

    # ---------------------------------------------------------
    # Painting
    # ---------------------------------------------------------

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

        # -----------------------------------------------------
        # Very subtle hover glow
        # -----------------------------------------------------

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

        # -----------------------------------------------------
        # Gear
        # -----------------------------------------------------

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

        # -----------------------------------------------------
        # Inner cutout
        # -----------------------------------------------------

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

        # -----------------------------------------------------
        # Fine inner ring
        # -----------------------------------------------------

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

    The header itself has no visible background surface.
    Navigation controls float directly over AppCanvas.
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
            10
        )

        # ---------------------------------------------------------
        # Brand
        # ---------------------------------------------------------

        brand = QWidget(
            self
        )

        brand.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        brand_layout = QHBoxLayout(
            brand
        )

        brand_layout.setContentsMargins(
            4,
            0,
            8,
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

        root.addWidget(
            brand,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        # ---------------------------------------------------------
        # Navigation
        # ---------------------------------------------------------

        navigation = QWidget(
            self
        )

        navigation.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        nav_layout = QHBoxLayout(
            navigation
        )

        nav_layout.setContentsMargins(
            4,
            0,
            4,
            0,
        )

        nav_layout.setSpacing(
            3
        )

        items = [
            ("Inicio", True),
            ("Clientes", False),
            ("Servicios", False),
            ("Inventario", False),
            ("Caja", False),
            ("Reportes", False),
        ]

        self.nav_items = []

        for text, active in items:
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

            nav_layout.addWidget(
                item,
                0,
                Qt.AlignmentFlag.AlignVCenter,
            )

        root.addWidget(
            navigation,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        root.addStretch(
            1
        )

        # ---------------------------------------------------------
        # Search
        # ---------------------------------------------------------

        search = QPushButton(
            "⌕  Buscar"
        )

        search.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        search.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        search.setFixedHeight(
            38
        )

        search.setMinimumWidth(
            108
        )

        search.setStyleSheet(
            """
            QPushButton {
                background: rgba(255, 255, 255, 118);
                color: #6F6879;
                border: 1px solid rgba(255, 255, 255, 180);
                border-radius: 19px;
                padding: 0 14px;
                font-family: "Segoe UI";
                font-size: 11px;
                font-weight: 500;
            }

            QPushButton:hover {
                background: rgba(255, 255, 255, 185);
                color: #503383;
                border: 1px solid rgba(185, 157, 223, 120);
            }

            QPushButton:pressed {
                background: rgba(233, 223, 247, 210);
            }
            """
        )

        root.addWidget(
            search,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        # ---------------------------------------------------------
        # Settings
        # ---------------------------------------------------------

        settings = SettingsButton(
            self
        )

        root.addWidget(
            settings,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )

        # ---------------------------------------------------------
        # User
        # ---------------------------------------------------------

        user = QWidget(
            self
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
            2,
            0,
        )

        user_layout.setSpacing(
            8
        )

        avatar = QLabel(
            "A"
        )

        avatar.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        avatar.setFixedSize(
            34,
            34,
        )

        avatar.setStyleSheet(
            """
            QLabel {
                background: rgba(147, 103, 207, 48);
                color: #633FA0;
                border: 1px solid rgba(147, 103, 207, 75);
                border-radius: 17px;
                font-family: "Segoe UI";
                font-size: 12px;
                font-weight: 700;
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

        root.addWidget(
            user,
            0,
            Qt.AlignmentFlag.AlignVCenter,
        )