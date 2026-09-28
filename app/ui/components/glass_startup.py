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



class GlassFireflyTransition(QWidget):
    """
    Animación especial del acceso.

    Las luciérnagas nacen alrededor del logo, se expanden suavemente
    y terminan orbitando el perímetro de la ventana GlassUI.
    """

    def __init__(self, parent):
        super().__init__(parent)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True,
        )
        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self._phase = 0.0
        self._opacity = 1.0
        self._time = 0.0
        self._closing = False

        random.seed(314159)
        self._particles = []

        for _ in range(11):
            self._particles.append(
                {
                    "angle": random.uniform(0.0, math.tau),
                    "radius": random.uniform(92.0, 142.0),
                    "speed": random.uniform(0.34, 0.62),
                    "phase": random.uniform(0.0, math.tau),
                    "size": random.uniform(1.8, 3.2),
                    "alpha": random.uniform(0.58, 1.0),
                }
            )

        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

        self._expand_animation = QPropertyAnimation(
            self,
            b"phase",
            self,
        )
        self._expand_animation.setDuration(1450)
        self._expand_animation.setStartValue(0.0)
        self._expand_animation.setEndValue(1.0)
        self._expand_animation.setEasingCurve(
            QEasingCurve.Type.InOutCubic
        )

        self._fade_animation = QPropertyAnimation(
            self,
            b"firefly_opacity",
            self,
        )
        self._fade_animation.setDuration(420)
        self._fade_animation.setStartValue(1.0)
        self._fade_animation.setEndValue(0.0)
        self._fade_animation.setEasingCurve(
            QEasingCurve.Type.InOutCubic
        )

        self._expand_animation.finished.connect(
            self._begin_fade
        )
        self._fade_animation.finished.connect(
            self._finish
        )

    def get_phase(self):
        return self._phase

    def set_phase(self, value):
        self._phase = float(value)
        self.update()

    phase = Property(
        float,
        get_phase,
        set_phase,
    )

    def get_firefly_opacity(self):
        return self._opacity

    def set_firefly_opacity(self, value):
        self._opacity = float(value)
        self.update()

    firefly_opacity = Property(
        float,
        get_firefly_opacity,
        set_firefly_opacity,
    )

    def start(self):
        self._phase = 0.0
        self._opacity = 1.0
        self._time = 0.0
        self._closing = False

        self.setGeometry(self.parentWidget().rect())
        self.show()
        self.raise_()
        self._timer.start()

        # Primero viven alrededor del logo unos instantes.
        QTimer.singleShot(
            520,
            self._start_expand,
        )

    def _start_expand(self):
        if self._closing:
            return

        self._expand_animation.start()

    def _begin_fade(self):
        if self._closing:
            return

        # Un pequeño momento orbitando toda la ventana antes de
        # desaparecer, para que la firma visual se alcance a leer.
        QTimer.singleShot(
            260,
            self._fade_animation.start,
        )

    def _finish(self):
        self._closing = True
        self._timer.stop()
        self.hide()
        self.deleteLater()

    def _tick(self):
        self._time += 0.016
        self.update()

    def paintEvent(self, event):
        parent = self.parentWidget()

        if parent is None:
            return

        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        window_center = QPointF(
            self.width() / 2.0,
            self.height() / 2.0,
        )

        logo = getattr(parent, "logo", None)

        if logo is not None:
            logo_center = QPointF(
                logo.mapTo(
                    self,
                    logo.rect().center(),
                )
            )
        else:
            logo_center = window_center

        # Al inicio las luciérnagas abrazan el logo.
        start_rx = min(118.0, self.width() * 0.30)
        start_ry = min(62.0, self.height() * 0.14)

        # La órbita final queda ligeramente fuera del cristal.
        end_rx = self.width() / 2.0 + 28.0
        end_ry = self.height() / 2.0 + 28.0

        phase = self._phase
        eased = phase * phase * (3.0 - 2.0 * phase)

        for particle in self._particles:
            t = self._time

            angle = (
                particle["angle"]
                + t * particle["speed"]
            )

            wobble = math.sin(
                t * 1.4 + particle["phase"]
            )

            rx = (
                start_rx
                + (
                    end_rx - start_rx
                ) * eased
                + wobble * (7.0 * (1.0 - phase))
            )

            ry = (
                start_ry
                + (
                    end_ry - start_ry
                ) * eased
                + math.cos(
                    t * 1.2 + particle["phase"]
                ) * (
                    5.0 * (1.0 - phase)
                )
            )

            center = QPointF(
                logo_center.x()
                + (
                    window_center.x()
                    - logo_center.x()
                ) * eased,
                logo_center.y()
                + (
                    window_center.y()
                    - logo_center.y()
                ) * eased,
            )

            x = center.x() + math.cos(angle) * rx
            y = center.y() + math.sin(angle) * ry

            pulse = (
                0.55
                + 0.45 * math.sin(
                    t * 2.6 + particle["phase"]
                )
            )

            strength = (
                self._opacity
                * particle["alpha"]
                * pulse
            )

            light_radius = particle["size"] * (
                2.2 + pulse
            )

            gradient = QRadialGradient(
                QPointF(x, y),
                light_radius * 4.0,
            )

            gradient.setColorAt(
                0.0,
                QColor(
                    255,
                    255,
                    255,
                    int(225 * strength),
                ),
            )
            gradient.setColorAt(
                0.20,
                QColor(
                    230,
                    211,
                    248,
                    int(145 * strength),
                ),
            )
            gradient.setColorAt(
                0.58,
                QColor(
                    190,
                    153,
                    225,
                    int(50 * strength),
                ),
            )
            gradient.setColorAt(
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
            painter.setBrush(gradient)
            painter.drawEllipse(
                QPointF(x, y),
                light_radius * 4.0,
                light_radius * 4.0,
            )

        painter.end()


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
        Transición limpia splash -> login.

        El logo no viaja entre ventanas. El splash se desvanece mientras
        el GlassDialog entra con un pequeño zoom. Las luciérnagas son el
        elemento que conecta ambas escenas y después rodean toda la ventana.
        """
        if self._transition_animation is not None:
            return

        login_dialog.prepare_logo_transition()
        login_dialog.center_for_logo_transition()
        login_dialog.show()

        app = QApplication.instance()
        if app is not None:
            app.processEvents()

        # El login aparece exactamente en su posición final.
        login_dialog.finish_logo_transition()

        center = login_dialog.frameGeometry().center()
        final_geometry = login_dialog.geometry()

        start_width = max(
            1,
            int(final_geometry.width() * 0.97),
        )
        start_height = max(
            1,
            int(final_geometry.height() * 0.97),
        )

        start_geometry = QRect(
            center.x() - start_width // 2,
            center.y() - start_height // 2,
            start_width,
            start_height,
        )

        login_dialog.setGeometry(start_geometry)
        login_dialog.setWindowOpacity(0.0)

        fireflies = GlassFireflyTransition(login_dialog)
        login_dialog._firefly_transition = fireflies

        fireflies.setGeometry(login_dialog.rect())
        fireflies.show()
        fireflies.raise_()

        login_animation = QPropertyAnimation(
            login_dialog,
            b"geometry",
            login_dialog,
        )
        login_animation.setDuration(520)
        login_animation.setStartValue(start_geometry)
        login_animation.setEndValue(final_geometry)
        login_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        login_opacity = QPropertyAnimation(
            login_dialog,
            b"windowOpacity",
            login_dialog,
        )
        login_opacity.setDuration(470)
        login_opacity.setStartValue(0.0)
        login_opacity.setEndValue(1.0)
        login_opacity.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        splash_opacity = QPropertyAnimation(
            self,
            b"opacity",
            self,
        )
        splash_opacity.setDuration(420)
        splash_opacity.setStartValue(self._opacity)
        splash_opacity.setEndValue(0.0)
        splash_opacity.setEasingCurve(
            QEasingCurve.Type.InOutCubic
        )

        def finish():
            login_dialog.setGeometry(final_geometry)
            login_dialog.setWindowOpacity(1.0)

            self._transition_animation = None
            self._transition_opacity = None

            self.close()

        login_animation.valueChanged.connect(
            lambda _value: fireflies.setGeometry(
                login_dialog.rect()
            )
        )

        login_animation.finished.connect(finish)

        self._transition_animation = login_animation
        self._transition_opacity = splash_opacity

        fireflies.start()
        login_animation.start()
        login_opacity.start()
        splash_opacity.start()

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