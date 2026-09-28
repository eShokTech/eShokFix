import math
import random
import sys

from PySide6.QtCore import (
    QEasingCurve,
    QPointF,
    Property,
    QPropertyAnimation,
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

    El logo permanece completamente estable.
    Las pequeñas luces funcionan como luciérnagas
    alrededor del logo.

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
        # Luciérnagas
        # -----------------------------------------------------

        random.seed(42)

        self._fireflies = []

        for index in range(12):
            self._fireflies.append(
                {
                    "angle": random.uniform(
                        0.0,
                        math.tau,
                    ),
                    "radius": random.uniform(
                        135.0,
                        235.0,
                    ),
                    "speed": random.uniform(
                        0.35,
                        0.75,
                    ),
                    "phase": random.uniform(
                        0.0,
                        math.tau,
                    ),
                    "size": random.uniform(
                        2.0,
                        4.0,
                    ),
                    "alpha": random.uniform(
                        0.55,
                        1.0,
                    ),
                }
            )

        self._firefly_time = 0.0

        self._timer = QTimer(self)

        self._timer.setInterval(16)

        self._timer.timeout.connect(
            self._animate_fireflies
        )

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
        # Luciérnagas
        # -----------------------------------------------------

        self._scale_animation = QPropertyAnimation(
            self,
            b"scale",
            self,
        )
        self._scale_animation.setDuration(950)
        self._scale_animation.setStartValue(0.72)
        self._scale_animation.setEndValue(1.0)
        self._scale_animation.setEasingCurve(
            QEasingCurve.Type.OutBack
        )

        self._sweep_animation = QPropertyAnimation(
            self,
            b"sweep",
            self,
        )
        self._sweep_animation.setDuration(760)
        self._sweep_animation.setStartValue(0.0)
        self._sweep_animation.setEndValue(1.0)
        self._sweep_animation.setEasingCurve(
            QEasingCurve.Type.InOutCubic
        )
        self._sweep_animation.finished.connect(
            lambda: self.set_sweep(0.0)
        )

        self._firefly_animation = QPropertyAnimation(
            self,
            b"firefly_strength",
            self,
        )

        self._firefly_animation.setDuration(
            900
        )

        self._firefly_animation.setStartValue(
            0.0
        )

        self._firefly_animation.setEndValue(
            1.0
        )

        self._firefly_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        self._fade_animation.start()
        self._glow_animation.start()
        self._scale_animation.start()
        self._firefly_animation.start()

        QTimer.singleShot(
            920,
            self._sweep_animation.start,
        )

        QTimer.singleShot(
            2300,
            self._start_exit,
        )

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

        fade_out.setDuration(420)

        fade_out.setStartValue(self._opacity)
        fade_out.setEndValue(0.72)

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

        self.ready_for_login.emit()


    def finish_without_transition(self):
        self._timer.stop()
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
        Transición splash -> login mediante un único overlay de pantalla.

        El logo animado y sus dos posiciones viven en el mismo sistema
        de coordenadas. Esto evita el desplazamiento que aparece al
        mezclar dos ventanas top-level durante una transición.
        """
        if self._transition_logo is not None:
            return

        login_dialog.prepare_logo_transition()
        login_dialog.center_for_logo_transition()
        login_dialog.show()

        app = QApplication.instance()
        if app is not None:
            app.processEvents()

        target_global = login_dialog.logo_global_geometry()

        screen = login_dialog.screen()
        if screen is None:
            screen = QApplication.primaryScreen()

        if screen is None:
            return

        screen_rect = screen.availableGeometry()

        overlay = QWidget(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        overlay.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )
        overlay.setAttribute(
            Qt.WidgetAttribute.WA_DeleteOnClose,
            True,
        )
        overlay.setGeometry(screen_rect)
        overlay.show()
        overlay.raise_()

        # Tamaño visual REAL del logo que se está dibujando en el splash.
        displayed_logo = self._logo.scaled(
            self._logo_size,
            self._logo_size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        cropped = self._cropped_logo()

        if self._logo.width() > 0:
            scale = displayed_logo.width() / self._logo.width()
        else:
            scale = 1.0

        source_width = max(
            1,
            int(round(cropped.width() * scale)),
        )
        source_height = max(
            1,
            int(round(cropped.height() * scale)),
        )

        source = cropped.scaled(
            source_width,
            source_height,
            Qt.AspectRatioMode.IgnoreAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        source_global = QRect(
            self.x()
            + (
                self.width()
                - displayed_logo.width()
            ) // 2
            + (
                displayed_logo.width()
                - source.width()
            ) // 2,
            self.y()
            + (
                self.height()
                - displayed_logo.height()
            ) // 2
            + (
                displayed_logo.height()
                - source.height()
            ) // 2,
            source.width(),
            source.height(),
        )

        source_local = QRect(
            overlay.mapFromGlobal(
                source_global.topLeft()
            ),
            source_global.size(),
        )

        target_local = QRect(
            overlay.mapFromGlobal(
                target_global.topLeft()
            ),
            target_global.size(),
        )

        # El logo es hijo del overlay. Nunca vuelve a ser una ventana
        # independiente durante la animación.
        transition = QLabel(overlay)
        transition.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )
        transition.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        transition.setPixmap(source)
        transition.setGeometry(source_local)
        transition.show()
        transition.raise_()

        self._transition_logo = transition
        self._transition_overlay = overlay

        animation = QPropertyAnimation(
            transition,
            b"geometry",
            transition,
        )
        animation.setDuration(1100)
        animation.setStartValue(source_local)
        animation.setEndValue(target_local)
        animation.setEasingCurve(
            QEasingCurve.Type.InOutCubic
        )

        opacity = QPropertyAnimation(
            self,
            b"opacity",
            self,
        )
        opacity.setDuration(1100)
        opacity.setStartValue(self._opacity)
        opacity.setEndValue(0.0)
        opacity.setEasingCurve(
            QEasingCurve.Type.InOutCubic
        )

        def finish_transition():
            login_dialog.finish_logo_transition()
            transition.hide()
            overlay.close()

            self._transition_logo = None
            self._transition_overlay = None
            self._transition_animation = None
            self._transition_opacity = None

            self.close()
            self.finished.emit()

        animation.finished.connect(
            finish_transition
        )

        self._transition_animation = animation
        self._transition_opacity = opacity

        animation.start()
        opacity.start()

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
        # Luciérnagas
        # -----------------------------------------------------

        firefly_strength = (
            self._firefly_strength
            * opacity
        )

        if firefly_strength > 0.0:
            for firefly in self._fireflies:
                t = self._firefly_time

                angle = (
                    firefly["angle"]
                    + t
                    * firefly["speed"]
                )

                radius = (
                    firefly["radius"]
                    + math.sin(
                        t * 1.3
                        + firefly["phase"]
                    )
                    * 18.0
                )

                x = (
                    center_x
                    + math.cos(angle)
                    * radius
                )

                y = (
                    center_y
                    + math.sin(angle)
                    * radius
                    * 0.72
                )

                # Respiración individual
                pulse = (
                    0.55
                    + 0.45
                    * math.sin(
                        t * 2.8
                        + firefly["phase"]
                    )
                )

                strength = (
                    firefly_strength
                    * firefly["alpha"]
                    * pulse
                )

                radius_light = (
                    firefly["size"]
                    * (
                        1.5
                        + pulse
                    )
                )

                light = QRadialGradient(
                    QPointF(
                        x,
                        y,
                    ),
                    radius_light * 3.5,
                )

                light.setColorAt(
                    0.0,
                    QColor(
                        255,
                        255,
                        255,
                        int(
                            220
                            * strength
                        ),
                    ),
                )

                light.setColorAt(
                    0.22,
                    QColor(
                        224,
                        198,
                        245,
                        int(
                            145
                            * strength
                        ),
                    ),
                )

                light.setColorAt(
                    0.60,
                    QColor(
                        184,
                        139,
                        220,
                        int(
                            45
                            * strength
                        ),
                    ),
                )

                light.setColorAt(
                    1.0,
                    QColor(
                        180,
                        135,
                        220,
                        0,
                    ),
                )

                painter.setPen(
                    Qt.PenStyle.NoPen
                )

                painter.setBrush(
                    light
                )

                painter.drawEllipse(
                    QPointF(
                        x,
                        y,
                    ),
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