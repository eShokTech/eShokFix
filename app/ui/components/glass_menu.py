from PySide6.QtCore import (
    QEasingCurve,
    Property,
    QPropertyAnimation,
    QRectF,
    Qt,
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QMenu,
    QStyle,
)


class GlassMenu(QMenu):
    """
    Menú Glass de eShokFix.

    Características:
        - Superficie blanca/lila translúcida.
        - Bordes redondeados.
        - Sombra visual suave.
        - Hover lila sutil.
        - Reflejo blanco siguiendo el cursor.
        - Separadores Glass.
        - Estados disabled/checkable.
        - Compatible con submenús.
        - Puede utilizarse como menú normal
          o menú contextual.
    """

    def __init__(self, title="", parent=None):
        super().__init__(title, parent)

        self._hover_progress = 0.0
        self._hover_action = None
        self._mouse_position = None

        self.setWindowFlags(
            Qt.WindowType.Popup
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.NoDropShadowWindowHint
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground
        )

        self.setMouseTracking(True)

        self.setMinimumWidth(220)

        self.setStyleSheet(
            """
            QMenu {
                background: transparent;
                border: none;
                padding: 7px;
                color: #332D38;
            }

            QMenu::item {
                background: transparent;
                border: none;
                padding: 9px 14px;
                min-height: 18px;
                border-radius: 9px;
                color: #332D38;
            }

            QMenu::item:selected {
                background: transparent;
                color: #332D38;
            }

            QMenu::item:disabled {
                color: #AAA2AE;
            }

            QMenu::separator {
                height: 1px;
                background: rgba(205, 194, 212, 125);
                margin: 6px 10px;
            }
            """
        )

        self._hover_animation = QPropertyAnimation(
            self,
            b"hoverProgress",
            self,
        )

        self._hover_animation.setDuration(150)

        self._hover_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self.aboutToHide.connect(
            self._reset_visual_state
        )

    # ------------------------------------------------------------------
    # Hover animation
    # ------------------------------------------------------------------

    def getHoverProgress(self):
        return self._hover_progress

    def setHoverProgress(self, value):
        self._hover_progress = float(value)
        self.update()

    hoverProgress = Property(
        float,
        getHoverProgress,
        setHoverProgress,
    )

    # ------------------------------------------------------------------
    # Mouse interaction
    # ------------------------------------------------------------------

    def mouseMoveEvent(self, event):

        position = event.position().toPoint()

        self._mouse_position = position

        action = self.actionAt(position)

        if action != self._hover_action:

            self._hover_action = action

            self._hover_animation.stop()

            self._hover_animation.setStartValue(
                self._hover_progress
            )

            self._hover_animation.setEndValue(
                1.0 if action and action.isEnabled() else 0.0
            )

            self._hover_animation.start()

        super().mouseMoveEvent(event)

    def leaveEvent(self, event):

        self._hover_action = None
        self._mouse_position = None

        self._hover_animation.stop()

        self._hover_animation.setStartValue(
            self._hover_progress
        )

        self._hover_animation.setEndValue(0.0)

        self._hover_animation.start()

        super().leaveEvent(event)

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        self._paint_shadow(painter)
        self._paint_surface(painter)
        self._paint_hover(painter)

        painter.end()

        super().paintEvent(event)

    def _surface_rect(self):

        return QRectF(
            5.0,
            5.0,
            self.width() - 10.0,
            self.height() - 10.0,
        )

    def _surface_path(self):

        path = QPainterPath()

        path.addRoundedRect(
            self._surface_rect(),
            16.0,
            16.0,
        )

        return path

    def _paint_shadow(self, painter):

        rect = self._surface_rect().adjusted(
            1.0,
            3.0,
            -1.0,
            5.0,
        )

        shadow_path = QPainterPath()

        shadow_path.addRoundedRect(
            rect,
            17.0,
            17.0,
        )

        painter.fillPath(
            shadow_path,
            QColor(
                54,
                39,
                69,
                18,
            ),
        )

    def _paint_surface(self, painter):

        path = self._surface_path()

        painter.save()

        painter.setClipPath(path)

        gradient = QRadialGradient(
            self.width() * 0.78,
            self.height() * 0.08,
            max(self.width(), self.height()) * 0.95,
        )

        gradient.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255,
                244,
            ),
        )

        gradient.setColorAt(
            0.42,
            QColor(
                251,
                248,
                253,
                238,
            ),
        )

        gradient.setColorAt(
            1.0,
            QColor(
                238,
                232,
                243,
                228,
            ),
        )

        painter.fillPath(
            path,
            gradient,
        )

        # Upper Glass reflection.
        reflection = QRadialGradient(
            self.width() * 0.52,
            0.0,
            self.width() * 0.85,
        )

        reflection.setColorAt(
            0.0,
            QColor(
                255,
                255,
                255,
                58,
            ),
        )

        reflection.setColorAt(
            0.45,
            QColor(
                255,
                255,
                255,
                22,
            ),
        )

        reflection.setColorAt(
            1.0,
            QColor(
                255,
                255,
                255,
                0,
            ),
        )

        painter.fillRect(
            self.rect(),
            reflection,
        )

        painter.restore()

        # Fine outer edge.
        painter.setPen(
            QPen(
                QColor(
                    255,
                    255,
                    255,
                    175,
                ),
                1.0,
            )
        )

        painter.drawPath(path)

        # Inner Glass edge.
        inner_path = QPainterPath()

        inner_path.addRoundedRect(
            self._surface_rect().adjusted(
                1.0,
                1.0,
                -1.0,
                -1.0,
            ),
            15.0,
            15.0,
        )

        painter.setPen(
            QPen(
                QColor(
                    210,
                    197,
                    222,
                    55,
                ),
                0.8,
            )
        )

        painter.drawPath(inner_path)

    def _paint_hover(self, painter):

        action = self._hover_action

        if action is None:
            return

        if not action.isEnabled():
            return

        if self._hover_progress <= 0.001:
            return

        rect = self.actionGeometry(action)

        if not rect.isValid():
            return

        rect = QRectF(rect).adjusted(
            5.0,
            1.0,
            -5.0,
            -1.0,
        )

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            9.0,
            9.0,
        )

        progress = self._hover_progress

        painter.save()

        painter.fillPath(
            path,
            QColor(
                139,
                88,
                199,
                int(22 * progress),
            ),
        )

        inner_rect = rect.adjusted(
            1.0,
            1.0,
            -1.0,
            -1.0,
        )

        inner_path = QPainterPath()

        inner_path.addRoundedRect(
            inner_rect,
            8.0,
            8.0,
        )

        painter.fillPath(
            inner_path,
            QColor(
                184,
                145,
                220,
                int(9 * progress),
            ),
        )

        # White pointer-following illumination.
        if self._mouse_position is not None:

            mouse_x = self._mouse_position.x()
            mouse_y = self._mouse_position.y()

            if rect.contains(
                mouse_x,
                mouse_y,
            ):

                painter.setClipPath(path)

                glow = QRadialGradient(
                    mouse_x,
                    mouse_y,
                    52.0,
                )

                glow.setColorAt(
                    0.0,
                    QColor(
                        255,
                        255,
                        255,
                        int(54 * progress),
                    ),
                )

                glow.setColorAt(
                    0.30,
                    QColor(
                        255,
                        255,
                        255,
                        int(28 * progress),
                    ),
                )

                glow.setColorAt(
                    0.70,
                    QColor(
                        255,
                        255,
                        255,
                        int(8 * progress),
                    ),
                )

                glow.setColorAt(
                    1.0,
                    QColor(
                        255,
                        255,
                        255,
                        0,
                    ),
                )

                painter.fillRect(
                    rect,
                    glow,
                )

        painter.restore()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _reset_visual_state(self):

        self._hover_animation.stop()

        self._hover_progress = 0.0
        self._hover_action = None
        self._mouse_position = None

        self.update()

    def addSeparator(self):

        return super().addSeparator()

    def addGlassAction(
        self,
        text,
        triggered=None,
        checkable=False,
        checked=False,
        enabled=True,
    ):

        action = self.addAction(text)

        action.setCheckable(checkable)
        action.setChecked(checked)
        action.setEnabled(enabled)

        if triggered is not None:
            action.triggered.connect(triggered)

        return action

    def addGlassSubMenu(self, text):

        submenu = GlassMenu(
            text,
            self,
        )

        action = self.addMenu(submenu)

        return submenu

    @classmethod
    def showContextMenu(
        cls,
        parent,
        position,
        builder,
    ):

        menu = cls(
            parent=parent
        )

        builder(menu)

        menu.exec(
            position
        )

        menu.deleteLater()

    def sizeHint(self):

        size = super().sizeHint()

        size.setWidth(
            max(
                size.width(),
                220,
            )
        )

        return size