import sys

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    Property,
    QPropertyAnimation,
    QPauseAnimation,
    QSequentialAnimationGroup,
    QRect,
    QTimer,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPixmap,
    QRadialGradient,
    QLinearGradient,
)
from PySide6.QtWidgets import QApplication, QLabel, QWidget



class GlassStartup(QWidget):
    """
    eShokFix UIGlass Startup V0.3.

    El logo PNG real es el protagonista.

    La ventana es transparente y solamente ocupa
    el espacio necesario alrededor del logo.

    El logo es el protagonista del arranque.

    Una pasada de acabado platino recorre el logo tres veces,
    con pausas suaves entre cada pasada para dar sensación
    de carga sin sentirse acelerada.

    Al terminar completamente la animación de salida,
    emite la señal `finished` para que el flujo principal
    pueda continuar.
    """

    finished = Signal()
    ready_for_login = Signal()

    def __init__(self):
        super().__init__()

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_DeleteOnClose,
            True,
        )

        self._logo = QPixmap(
            "app/assets/eShokFixLogo.png"
        )

        # -----------------------------------------------------
        # Tamaño de la ventana
        # -----------------------------------------------------

        self._logo_size = 380
        self._padding = 90

        window_size = (
            self._logo_size
            + self._padding * 2
        )

        self.setFixedSize(
            window_size,
            window_size,
        )

        # -----------------------------------------------------
        # Animación
        # -----------------------------------------------------

        self._opacity = 0.0

        # El logo NO se reescala.
        self._scale = 0.72
        self._sweep = 0.0

        self._glow = 0.0

        self._fade_animation = None
        self._glow_animation = None
        self._scale_animation = None
        self._sweep_group = None
        self._exit_animation = None
        self._transition_logo = None
        self._transition_overlay = None
        self._transition_animation = None
        self._transition_opacity = None

        # Evita iniciar dos veces el splash.
        self._started = False
        self._finished = False


    # ---------------------------------------------------------
    # Properties
    # ---------------------------------------------------------

    def get_opacity(self):
        return self._opacity

    def set_opacity(self, value):
        self._opacity = float(value)
        self.update()

    opacity = Property(
        float,
        get_opacity,
        set_opacity,
    )

    def get_scale(self):
        return self._scale

    def set_scale(self, value):
        self._scale = float(value)
        self.update()

    scale = Property(
        float,
        get_scale,
        set_scale,
    )

    def get_sweep(self):
        return self._sweep

    def set_sweep(self, value):
        self._sweep = float(value)
        self.update()

    sweep = Property(
        float,
        get_sweep,
        set_sweep,
    )

    def get_glow(self):
        return self._glow

    def set_glow(self, value):
        self._glow = float(value)
        self.update()

    glow = Property(
        float,
        get_glow,
        set_glow,
    )


    # ---------------------------------------------------------
    # Position
    # ---------------------------------------------------------

    def _center_window(self):
        screen = QApplication.primaryScreen()

        if screen is None:
            return

        geometry = screen.availableGeometry()

        x = (
            geometry.x()
            + (
                geometry.width()
                - self.width()
            ) // 2
        )

        y = (
            geometry.y()
            + (
                geometry.height()
                - self.height()
            ) // 2
        )

        self.move(x, y)

    # ---------------------------------------------------------
    # Start
    # ---------------------------------------------------------

    def start(self):
        if self._started:
            return

        self._started = True
        self._finished = False

        self._center_window()

        self._timer.start()

        # -----------------------------------------------------
        # Opacidad
        # -----------------------------------------------------

        self._fade_animation = QPropertyAnimation(
            self,
            b"opacity",
            self,
        )

        self._fade_animation.setDuration(
            850
        )

        self._fade_animation.setStartValue(
            0.0
        )

        self._fade_animation.setEndValue(
            1.0
        )

        self._fade_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        # -----------------------------------------------------
        # Halo
        # -----------------------------------------------------

        self._glow_animation = QPropertyAnimation(
            self,
            b"glow",
            self,
        )

        self._glow_animation.setDuration(
            900
        )

        self._glow_animation.setStartValue(
            0.0
        )

        self._glow_animation.setEndValue(
            1.0
        )

        self._glow_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )


        # -----------------------------------------------------
        # PNG
        # -----------------------------------------------------

        painter.setOpacity(
            opacity
        )

        painter.drawPixmap(
            draw_x,
            draw_y,
            target_pixmap,
        )

        if self._sweep > 0.0:
            # La luz no debe parecer una barra que cruza el logo.
            # Convierte temporalmente la zona alcanzada en acabado
            # platino y deja un destello muy fino en su centro.
            logo_layer = QPixmap(target_pixmap.size())
            logo_layer.fill(
                Qt.GlobalColor.transparent
            )

            logo_painter = QPainter(logo_layer)
            logo_painter.drawPixmap(
                0,
                0,
                target_pixmap,
            )

            sweep_x = (
                -target_pixmap.width() * 0.22
                + target_pixmap.width() * 1.44 * self._sweep
            )

            platinum = QLinearGradient(
                sweep_x - target_pixmap.width() * 0.30,
                0,
                sweep_x + target_pixmap.width() * 0.30,
                0,
            )

            platinum.setColorAt(
                0.0,
                QColor(220, 220, 226, 0),
            )
            platinum.setColorAt(
                0.34,
                QColor(232, 234, 240, 70),
            )
            platinum.setColorAt(
                0.47,
                QColor(250, 250, 255, 150),
            )
            platinum.setColorAt(
                0.50,
                QColor(255, 255, 255, 225),
            )
            platinum.setColorAt(
                0.53,
                QColor(250, 250, 255, 150),
            )
            platinum.setColorAt(
                0.66,
                QColor(232, 234, 240, 70),
            )
            platinum.setColorAt(
                1.0,
                QColor(220, 220, 226, 0),
            )

            logo_painter.setCompositionMode(
                QPainter.CompositionMode.CompositionMode_SourceIn
            )
            logo_painter.setPen(Qt.PenStyle.NoPen)
            logo_painter.setBrush(platinum)
            logo_painter.drawRect(
                0,
                0,
                logo_layer.width(),
                logo_layer.height(),
            )
            logo_painter.end()

            painter.drawPixmap(
                draw_x,
                draw_y,
                logo_layer,
            )

        painter.end()


# -------------------------------------------------------------
# Standalone test
# -------------------------------------------------------------

def main():
    app = QApplication(sys.argv)

    startup = GlassStartup()

    startup.show()
    startup.start()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()