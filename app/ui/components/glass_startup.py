import math
import random
import sys

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    Property,
    QPropertyAnimation,
    QSequentialAnimationGroup,
    QPauseAnimation,
    QRectF,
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



class PlatinumRevealOverlay(QWidget):
    """Cortina platino para revelar y recorrer una ventana GlassUI."""

    def __init__(self, target, parent=None):
        super().__init__(parent)

        self._target = target
        self._progress = 0.0
        self._mode = "reveal"

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_DeleteOnClose,
            True,
        )

        self._sync_geometry()

    def get_progress(self):
        return self._progress

    def set_progress(self, value):
        self._progress = float(value)
        self.update()

    progress = Property(
        float,
        get_progress,
        set_progress,
    )

    def set_mode(self, mode):
        self._mode = mode
        self.update()

    def _sync_geometry(self):
        self.setGeometry(self._target.frameGeometry())

    def _band_x(self):
        width = max(1, self.width())
        if self._mode == "reveal":
            return -width * 0.08 + width * 1.08 * self._progress
        return -width * 0.22 + width * 1.44 * self._progress

    def _draw_platinum_band(self, painter, x):
        width = max(1.0, float(self.width()))
        band = width * (0.24 if self._mode == "reveal" else 0.18)

        gradient = QLinearGradient(
            x - band,
            0,
            x + band,
            0,
        )
        gradient.setColorAt(0.00, QColor(220, 220, 226, 0))
        gradient.setColorAt(0.28, QColor(232, 234, 240, 55))
        gradient.setColorAt(0.44, QColor(248, 249, 253, 125))
        gradient.setColorAt(0.50, QColor(255, 255, 255, 235))
        gradient.setColorAt(0.56, QColor(248, 249, 253, 125))
        gradient.setColorAt(0.72, QColor(232, 234, 240, 55))
        gradient.setColorAt(1.00, QColor(220, 220, 226, 0))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(gradient)
        painter.drawRect(
            QRectF(
                x - band,
                0,
                band * 2,
                self.height(),
            )
        )

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = QRectF(
            0.5,
            0.5,
            max(1.0, self.width() - 1.0),
            max(1.0, self.height() - 1.0),
        )

        painter.save()
        painter.setClipPath(
            self._rounded_path(rect, 30.0)
        )

        if self._mode == "reveal":
            painter.fillRect(
                rect,
                QColor(246, 246, 250, 252),
            )

            reveal_width = rect.width() * self._progress
            if reveal_width > 0:
                painter.setCompositionMode(
                    QPainter.CompositionMode.CompositionMode_Clear
                )
                painter.fillRect(
                    QRectF(
                        rect.left(),
                        rect.top(),
                        reveal_width,
                        rect.height(),
                    ),
                    Qt.GlobalColor.transparent,
                )
                painter.setCompositionMode(
                    QPainter.CompositionMode.CompositionMode_SourceOver
                )

        self._draw_platinum_band(
            painter,
            self._band_x(),
        )

        painter.restore()
        painter.end()

    def _rounded_path(self, rect, radius):
        from PySide6.QtGui import QPainterPath

        path = QPainterPath()
        path.addRoundedRect(
            rect,
            radius,
            radius,
        )
        return path


class GlassStartup(QWidget):
    """
    eShokFix UIGlass Startup V0.3.

    El logo PNG real es el protagonista.

    La ventana es transparente y solamente ocupa
    el espacio necesario alrededor del logo.

    El logo es el protagonista del arranque.

    El acabado platino recorre el logo tres veces,
    con pausas suaves para dar sensación de carga.

    Al terminar completamente la animación de salida,
    emite la señal `finished` para que el flujo principal
    pueda continuar.
    """

    finished = Signal()
    ready_for_login = Signal()
    platinum_finished = Signal()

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
        self._firefly_strength = 0.0

        self._fade_animation = None
        self._glow_animation = None
        self._scale_animation = None
        self._sweep_animation = None
        self._firefly_animation = None
        self._exit_animation = None
        self._transition_logo = None
        self._transition_overlay = None
        self._transition_animation = None
        self._transition_opacity = None

        # Evita iniciar dos veces el splash.
        self._started = False
        self._finished = False

        # -----------------------------------------------------
        # Luciérnagas del splash
        # -----------------------------------------------------

        random.seed(42)
        self._fireflies = []

        for index in range(12):
            self._fireflies.append(
                {
                    "angle": random.uniform(0.0, math.tau),
                    "radius": random.uniform(135.0, 235.0),
                    "speed": random.uniform(0.35, 0.75),
                    "phase": random.uniform(0.0, math.tau),
                    "size": random.uniform(2.0, 4.0),
                    "alpha": random.uniform(0.55, 1.0),
                }
            )

        self._firefly_time = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._animate_fireflies)

        # -----------------------------------------------------
        # Posición
        # -----------------------------------------------------

        self._center_window()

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

    def get_firefly_strength(self):
        return self._firefly_strength

    def set_firefly_strength(self, value):
        self._firefly_strength = float(value)
        self.update()

    firefly_strength = Property(
        float,
        get_firefly_strength,
        set_firefly_strength,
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

        self._fade_animation = QPropertyAnimation(self, b"opacity", self)
        self._fade_animation.setDuration(850)
        self._fade_animation.setStartValue(0.0)
        self._fade_animation.setEndValue(1.0)
        self._fade_animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._glow_animation = QPropertyAnimation(self, b"glow", self)
        self._glow_animation.setDuration(900)
        self._glow_animation.setStartValue(0.0)
        self._glow_animation.setEndValue(1.0)
        self._glow_animation.setEasingCurve(QEasingCurve.Type.OutCubic)

        self._scale_animation = QPropertyAnimation(self, b"scale", self)
        self._scale_animation.setDuration(950)
        self._scale_animation.setStartValue(0.72)
        self._scale_animation.setEndValue(1.0)
        self._scale_animation.setEasingCurve(QEasingCurve.Type.OutBack)

        # Tres pasadas platino con pausas, para que se sientan
        # como una carga elegante y no como tres destellos seguidos.
        sweep_group = QSequentialAnimationGroup(self)

        for index in range(3):
            sweep = QPropertyAnimation(self, b"sweep", self)
            sweep.setDuration(1500)
            sweep.setStartValue(0.0)
            sweep.setEndValue(1.0)
            sweep.setEasingCurve(QEasingCurve.Type.InOutCubic)
            sweep.finished.connect(lambda: self.set_sweep(0.0))
            sweep_group.addAnimation(sweep)

            if index < 2:
                sweep_group.addAnimation(QPauseAnimation(750))

        self._sweep_group = sweep_group
        self._sweep_group.finished.connect(self._on_platinum_finished)

        self._timer.start()

        self._firefly_animation = QPropertyAnimation(
            self,
            b"firefly_strength",
            self,
        )
        self._firefly_animation.setDuration(900)
        self._firefly_animation.setStartValue(0.0)
        self._firefly_animation.setEndValue(1.0)
        self._firefly_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._fade_animation.start()
        self._glow_animation.start()
        self._scale_animation.start()
        self._firefly_animation.start()

        QTimer.singleShot(1100, self._sweep_group.start)

    # ---------------------------------------------------------
    # Platinum reveal
    # ---------------------------------------------------------

    def _on_platinum_finished(self):
        if self._finished or self._transition_animation is not None:
            return
        self.platinum_finished.emit()

    # ---------------------------------------------------------
    # Exit
    # ---------------------------------------------------------

    def _start_exit(self):
        if self._finished:
            return

        fade_out = QPropertyAnimation(
            self,
            b"opacity",
            self,
        )

        fade_out.setDuration(650)

        fade_out.setStartValue(self._opacity)
        fade_out.setEndValue(0.0)

        fade_out.setEasingCurve(
            QEasingCurve.Type.InOutCubic
        )

        fade_out.finished.connect(
            self._finish_startup
        )

        self._exit_animation = fade_out

        fade_out.start()

    def _finish_startup(self):
        if self._finished:
            return

        self._finished = True
        self._timer.stop()
        self.finished.emit()
        self.ready_for_login.emit()


    def finish_without_transition(self):
        self._opacity = 0.0
        self.update()
        self.close()

    def _cropped_logo(self):
        image = self._logo.toImage().convertToFormat(
            self._logo.toImage().format()
        )

        width = image.width()
        height = image.height()
        min_x, min_y = width, height
        max_x, max_y = -1, -1

        for y in range(height):
            for x in range(width):
                if image.pixelColor(x, y).alpha() > 12:
                    min_x = min(min_x, x)
                    min_y = min(min_y, y)
                    max_x = max(max_x, x)
                    max_y = max(max_y, y)

        if max_x < min_x or max_y < min_y:
            return self._logo

        return QPixmap.fromImage(
            image.copy(
                min_x,
                min_y,
                max_x - min_x + 1,
                max_y - min_y + 1,
            )
        )

    def transition_to_login(self, login_dialog):
        """
        Dos momentos distintos:

        1. El logo termina sus tres platinados y desaparece.
        2. El login ya está colocado detrás de una cortina. Un platinado
           de izquierda a derecha va revelando la ventana.
        3. Cuando queda completamente visible, otro platinado rápido
           recorre toda la ventana como acabado final.
        """
        if self._transition_animation is not None:
            return

        login_dialog.prepare_logo_transition()
        login_dialog.center_for_logo_transition()
        login_dialog.setWindowOpacity(1.0)
        login_dialog.show()

        app = QApplication.instance()
        if app is not None:
            app.processEvents()

        login_dialog.center_for_logo_transition()
        login_dialog.finish_logo_transition()
        login_dialog.setWindowOpacity(1.0)

        overlay = PlatinumRevealOverlay(login_dialog)
        overlay._sync_geometry()
        overlay.show()
        overlay.raise_()

        if app is not None:
            app.processEvents()

        self._opacity = 0.0
        self.update()

        reveal = QPropertyAnimation(
            overlay,
            b"progress",
            overlay,
        )
        reveal.setDuration(900)
        reveal.setStartValue(0.0)
        reveal.setEndValue(1.0)
        reveal.setEasingCurve(
            QEasingCurve.Type.InOutCubic
        )

        sweep = QPropertyAnimation(
            overlay,
            b"progress",
            overlay,
        )
        sweep.setDuration(460)
        sweep.setStartValue(0.0)
        sweep.setEndValue(1.0)
        sweep.setEasingCurve(
            QEasingCurve.Type.InOutCubic
        )

        def start_final_sweep():
            overlay.set_mode("sweep")
            overlay.set_progress(0.0)
            overlay.raise_()
            sweep.start()

        def finish_transition():
            overlay.close()
            overlay.deleteLater()
            login_dialog.setWindowOpacity(1.0)
            self._transition_animation = None
            self._transition_opacity = None
            self.close()

        reveal.finished.connect(start_final_sweep)
        sweep.finished.connect(finish_transition)

        self._transition_animation = reveal
        self._transition_opacity = sweep

        reveal.start()

    # ---------------------------------------------------------
    # Fireflies
    # ---------------------------------------------------------

    def _animate_fireflies(self):
        self._firefly_time += 0.016
        self.update()

    # ---------------------------------------------------------
    # Paint
    # ---------------------------------------------------------

    def paintEvent(self, event):
        painter = QPainter(self)

        if not painter.isActive():
            return

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        painter.setRenderHint(
            QPainter.RenderHint.SmoothPixmapTransform,
            True,
        )

        opacity = max(
            0.0,
            min(
                1.0,
                self._opacity,
            ),
        )

        if opacity <= 0.0:
            painter.end()
            return

        # -----------------------------------------------------
        # Logo
        # -----------------------------------------------------

        if self._logo.isNull():
            painter.end()
            return

        logo_size = max(
            1,
            int(self._logo_size * self._scale),
        )

        target_pixmap = self._logo.scaled(
            logo_size,
            logo_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        draw_x = (
            self.width()
            - target_pixmap.width()
        ) // 2

        draw_y = (
            self.height()
            - target_pixmap.height()
        ) // 2

        center_x = (
            draw_x
            + target_pixmap.width() / 2
        )

        center_y = (
            draw_y
            + target_pixmap.height() / 2
        )

        # -----------------------------------------------------
        # Halo lila
        # -----------------------------------------------------

        glow_strength = (
            self._glow
            * opacity
        )

        if glow_strength > 0.0:
            radius = (
                target_pixmap.width()
                * 0.68
            )

            gradient = QRadialGradient(
                QPointF(
                    center_x,
                    center_y,
                ),
                radius,
            )

            gradient.setColorAt(
                0.0,
                QColor(
                    157,
                    103,
                    210,
                    int(
                        34
                        * glow_strength
                    ),
                ),
            )

            gradient.setColorAt(
                0.45,
                QColor(
                    180,
                    135,
                    220,
                    int(
                        17
                        * glow_strength
                    ),
                ),
            )

            gradient.setColorAt(
                1.0,
                QColor(
                    200,
                    170,
                    235,
                    0,
                ),
            )

            painter.setPen(
                Qt.PenStyle.NoPen
            )

            painter.setBrush(
                gradient
            )

            painter.drawEllipse(
                QPointF(
                    center_x,
                    center_y,
                ),
                radius,
                radius,
            )

        # -----------------------------------------------------
        # Luciérnagas del splash
        # -----------------------------------------------------

        firefly_strength = self._firefly_strength * opacity

        if firefly_strength > 0.0:
            for firefly in self._fireflies:
                t = self._firefly_time
                angle = firefly["angle"] + t * firefly["speed"]
                radius = firefly["radius"] + math.sin(
                    t * 1.3 + firefly["phase"]
                ) * 18.0

                x = center_x + math.cos(angle) * radius
                y = center_y + math.sin(angle) * radius * 0.72

                pulse = 0.55 + 0.45 * math.sin(
                    t * 2.8 + firefly["phase"]
                )
                strength = (
                    firefly_strength
                    * firefly["alpha"]
                    * pulse
                )
                radius_light = firefly["size"] * (1.5 + pulse)

                light = QRadialGradient(
                    QPointF(x, y),
                    radius_light * 3.5,
                )
                light.setColorAt(
                    0.0,
                    QColor(255, 255, 255, int(220 * strength)),
                )
                light.setColorAt(
                    0.22,
                    QColor(224, 198, 245, int(145 * strength)),
                )
                light.setColorAt(
                    0.60,
                    QColor(184, 139, 220, int(45 * strength)),
                )
                light.setColorAt(
                    1.0,
                    QColor(180, 135, 220, 0),
                )

                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(light)
                painter.drawEllipse(
                    QPointF(x, y),
                    radius_light * 3.5,
                    radius_light * 3.5,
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