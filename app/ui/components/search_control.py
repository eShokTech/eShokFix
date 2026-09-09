from math import sin

from PySide6.QtCore import (
    QEasingCurve,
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
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QWidget,
)


class EmmeButton(QPushButton):
    """
    Botón de acceso a Emme.

    En estado normal representa el núcleo de Emme.
    Al activarse, SearchControl muestra el overlay expandido.
    """

    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    RESPONDING = "responding"

    def __init__(self, parent=None):
        super().__init__(parent)

        self._state = self.IDLE
        self._phase = 0.0

        self.setFixedSize(
            40,
            40,
        )

        self.setCursor(
            Qt.CursorShape.PointingHandCursor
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

        self._wave_animation = QPropertyAnimation(
            self,
            b"phase",
        )

        self._wave_animation.setDuration(
            850
        )

        self._wave_animation.setStartValue(
            0.0
        )

        self._wave_animation.setEndValue(
            6.283185307
        )

        self._wave_animation.setLoopCount(
            -1
        )

        self._wave_animation.setEasingCurve(
            QEasingCurve.Type.Linear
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

    def state(self):
        return self._state

    def set_state(self, state: str):
        if state not in (
            self.IDLE,
            self.LISTENING,
            self.PROCESSING,
            self.RESPONDING,
        ):
            return

        self._state = state

        if state in (
            self.LISTENING,
            self.RESPONDING,
        ):
            self._wave_animation.start()
        else:
            self._wave_animation.stop()

        self.update()

    def paintEvent(self, event):
        del event

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = self.rect()
        center = rect.center()

        # Halo exterior
        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setBrush(
            QColor(
                147,
                103,
                207,
                20,
            )
        )

        painter.drawEllipse(
            center,
            17,
            17,
        )

        # BurbujasGlass
        painter.setBrush(
            QColor(
                255,
                255,
                255,
                165,
            )
        )

        painter.setPen(
            QColor(
                147,
                103,
                207,
                90,
            )
        )

        painter.drawEllipse(
            center,
            14,
            14,
        )

        # Reflejo superior
        reflection = QPainterPath()

        reflection.addRoundedRect(
            center.x() - 11,
            center.y() - 11,
            22,
            9,
            7,
            7,
        )

        painter.fillPath(
            reflection,
            QColor(
                255,
                255,
                255,
                48,
            ),
        )

        # Núcleo de Emme
        painter.setBrush(
            QColor(
                120,
                80,
                184,
                245,
            )
        )

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.drawEllipse(
            center,
            4,
            4,
        )

        painter.end()


class EmmeOverlay(QWidget):
    """
    Superficie visual de Emme.

    El overlay ocupa la barra completa, pero la expansión
    nace visualmente desde la posición original del botón.
    """

    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    RESPONDING = "responding"

    def __init__(self, parent=None):
        super().__init__(parent)

        self._state = self.IDLE
        self._progress = 0.0
        self._phase = 0.0

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setVisible(
            False
        )

        # --------------------------------------------------
        # Animación de expansión
        # --------------------------------------------------

        self._expand_animation = QPropertyAnimation(
            self,
            b"progress",
        )

        self._expand_animation.setDuration(
            430
        )

        self._expand_animation.setEasingCurve(
            QEasingCurve.Type.OutCubic
        )

        # --------------------------------------------------
        # Animación de waveform
        # --------------------------------------------------

        self._wave_animation = QPropertyAnimation(
            self,
            b"phase",
        )

        self._wave_animation.setDuration(
            820
        )

        self._wave_animation.setStartValue(
            0.0
        )

        self._wave_animation.setEndValue(
            6.283185307
        )

        self._wave_animation.setLoopCount(
            -1
        )

        self._wave_animation.setEasingCurve(
            QEasingCurve.Type.Linear
        )

    # ======================================================
    # PROPIEDADES
    # ======================================================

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

    # ======================================================
    # ESTADO
    # ======================================================

    def state(self):
        return self._state

    def set_state(self, state: str):
        if state not in (
            self.IDLE,
            self.LISTENING,
            self.PROCESSING,
            self.RESPONDING,
        ):
            return

        self._state = state

        if state in (
            self.LISTENING,
            self.RESPONDING,
        ):
            self._wave_animation.start()
        else:
            self._wave_animation.stop()

        self.update()

    # ======================================================
    # EXPANDIR
    # ======================================================

    def expand(self):
        self._expand_animation.stop()

        self.setVisible(
            True
        )

        self.raise_()

        self._expand_animation.setStartValue(
            0.0
        )

        self._expand_animation.setEndValue(
            1.0
        )

        self._expand_animation.start()

    # ======================================================
    # CONTRAER
    # ======================================================

    def collapse(self, callback=None):
        self._expand_animation.stop()

        if callback is not None:
            self._expand_animation.finished.connect(
                callback
            )

        self._expand_animation.setStartValue(
            self._progress
        )

        self._expand_animation.setEndValue(
            0.0
        )

        self._expand_animation.start()

    # ======================================================
    # PAINT
    # ======================================================

    def paintEvent(self, event):
        del event

        if self._progress <= 0.001:
            return

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = self.rect()

        # --------------------------------------------------
        # GEOMETRÍA
        # --------------------------------------------------

        center = rect.center()

        button_center_x = rect.right() - 26

        origin_x = button_center_x

        target_x = center.x()

        emme_x = (
            origin_x
            + (
                target_x
                - origin_x
            )
            * self._progress
        )

        emme_center = center
        emme_center.setX(
            int(emme_x)
        )

        # --------------------------------------------------
        # SUPERFICIE GLASS
        # --------------------------------------------------

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            rect.height() / 2,
            rect.height() / 2,
        )

        painter.fillPath(
            path,
            QColor(
                255,
                255,
                255,
                int(
                    175
                    * self._progress
                ),
            ),
        )

        painter.fillPath(
            path,
            QColor(
                147,
                103,
                207,
                int(
                    16
                    * self._progress
                ),
            ),
        )

        painter.setPen(
            QColor(
                147,
                103,
                207,
                int(
                    80
                    * self._progress
                ),
            )
        )

        painter.drawPath(
            path
        )

        # --------------------------------------------------
        # REFLEJO SUPERIOR
        # --------------------------------------------------

        reflection = QPainterPath()

        reflection.addRoundedRect(
            rect.adjusted(
                1,
                1,
                -1,
                -int(
                    rect.height()
                    * 0.52
                ),
            ),
            rect.height() / 2,
            rect.height() / 2,
        )

        painter.fillPath(
            reflection,
            QColor(
                255,
                255,
                255,
                int(
                    38
                    * self._progress
                ),
            ),
        )

        # --------------------------------------------------
        # WAVEFORM
        # --------------------------------------------------

        if self._state in (
            self.LISTENING,
            self.RESPONDING,
        ):
            self._draw_waveform(
                painter,
                emme_center,
            )

        # --------------------------------------------------
        # NÚCLEO EMME
        # --------------------------------------------------

        core_radius = 14

        painter.setPen(
            QColor(
                147,
                103,
                207,
                100,
            )
        )

        painter.setBrush(
            QColor(
                255,
                255,
                255,
                205,
            )
        )

        painter.drawEllipse(
            emme_center,
            core_radius,
            core_radius,
        )

        # --------------------------------------------------
        # REFLEJO DEL NÚCLEO
        # --------------------------------------------------

        painter.setPen(
            Qt.PenStyle.NoPen
        )

        painter.setBrush(
            QColor(
                255,
                255,
                255,
                65,
            )
        )

        painter.drawEllipse(
            emme_center.x() - 10,
            emme_center.y() - 10,
            20,
            8,
        )

        # --------------------------------------------------
        # SÍMBOLO CENTRAL
        # --------------------------------------------------

        painter.setBrush(
            QColor(
                120,
                80,
                184,
                245,
            )
        )

        painter.drawEllipse(
            emme_center,
            4,
            4,
        )

        painter.end()

    # ======================================================
    # WAVEFORM DE EMME
    # ======================================================

    def _draw_waveform(
        self,
        painter,
        center,
    ):
        """
        Waveform vertical suave.

        No son ondas concéntricas.
        Son barras orgánicas de audio alrededor de Emme.
        """

        phase = self._phase

        bars = 35

        spacing = 5

        total_width = (
            (bars - 1)
            * spacing
        )

        start_x = (
            center.x()
            - total_width / 2
        )

        for index in range(bars):
            distance = abs(
                index
                - (bars - 1) / 2
            )

            envelope = max(
                0.25,
                1.0
                - distance
                / (
                    bars / 1.8
                ),
            )

            wave = (
                0.5
                + 0.5
                * sin(
                    phase
                    + index * 0.72
                )
            )

            height = (
                5
                + (
                    13
                    * envelope
                    * wave
                )
            )

            x = int(
                start_x
                + index * spacing
            )

            top = int(
                center.y()
                - height
            )

            bottom = int(
                center.y()
                + height
            )

            painter.setPen(
                QColor(
                    147,
                    103,
                    207,
                    int(
                        95
                        * envelope
                    ),
                )
            )

            painter.drawLine(
                x,
                top,
                x,
                bottom,
            )


class SearchControl(QWidget):
    """
    BurbujasGlass de búsqueda de eShokFix.

    La búsqueda real permanece debajo del overlay.

    Emme únicamente toma el frente visual cuando se activa.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True,
        )

        self.setFixedHeight(
            42
        )

        self.setMinimumWidth(
            300
        )

        self.setMaximumWidth(
            520
        )

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        self._emme_active = False

        self._build_ui()

    # ======================================================
    # UI
    # ======================================================

    def _build_ui(self):
        self._layout = QHBoxLayout(
            self
        )

        self._layout.setContentsMargins(
            14,
            0,
            6,
            0,
        )

        self._layout.setSpacing(
            8
        )

        # --------------------------------------------------
        # Campo de búsqueda
        # --------------------------------------------------

        self._input = QLineEdit()

        self._input.setPlaceholderText(
            "⌕   Buscar cliente, equipo o folio..."
        )

        self._input.setFrame(
            False
        )

        self._input.setStyleSheet(
            """
            QLineEdit {
                background: transparent;
                border: none;
                color: #292532;
                font-family: "Segoe UI";
                font-size: 12px;
                padding: 0;
            }

            QLineEdit:focus {
                background: transparent;
                border: none;
            }
            """
        )

        self._input.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Fixed,
        )

        # --------------------------------------------------
        # Botón Emme
        # --------------------------------------------------

        self._emme = EmmeButton(
            self
        )

        self._emme.clicked.connect(
            self.activate_emme
        )

        self._layout.addWidget(
            self._input
        )

        self._layout.addWidget(
            self._emme
        )

        # --------------------------------------------------
        # Overlay
        # --------------------------------------------------

        self._overlay = EmmeOverlay(
            self
        )

        self._overlay.setGeometry(
            self.rect()
        )

        self._overlay.mousePressEvent = (
            self._overlay_mouse_press
        )

        self._input.installEventFilter(
            self
        )

    # ======================================================
    # REDIMENSIONADO
    # ======================================================

    def resizeEvent(self, event):
        super().resizeEvent(
            event
        )

        self._overlay.setGeometry(
            self.rect()
        )

    # ======================================================
    # EVENT FILTER
    # ======================================================

    def eventFilter(
        self,
        watched,
        event,
    ):
        if (
            watched is self._input
            and event.type()
            == event.Type.MouseButtonPress
        ):
            if self._emme_active:
                self.deactivate_emme()

        return super().eventFilter(
            watched,
            event,
        )

    # ======================================================
    # CLICK SOBRE OVERLAY
    # ======================================================

    def _overlay_mouse_press(
        self,
        event,
    ):
        del event

        self.deactivate_emme()

    # ======================================================
    # ACTIVAR EMME
    # ======================================================

    def activate_emme(self):
        if self._emme_active:
            return

        self._emme_active = True

        self._overlay.set_state(
            EmmeOverlay.LISTENING
        )

        self._overlay.setVisible(
            True
        )

        self._overlay.raise_()

        self._emme.setVisible(
            False
        )

        self._overlay.expand()

    # ======================================================
    # DESACTIVAR EMME
    # ======================================================

    def deactivate_emme(self):
        if not self._emme_active:
            return

        self._emme_active = False

        self._overlay.collapse(
            self._finish_deactivate
        )

    def _finish_deactivate(self):
        try:
            self._overlay._expand_animation.finished.disconnect(
                self._finish_deactivate
            )
        except (RuntimeError, TypeError):
            pass

        self._overlay.setVisible(
            False
        )

        self._overlay.set_state(
            EmmeOverlay.IDLE
        )

        self._emme.setVisible(
            True
        )

        self._emme.raise_()

        self._input.setFocus()

    # ======================================================
    # API PÚBLICA
    # ======================================================

    def emme_button(self):
        return self._emme

    def search_input(self):
        return self._input

    def set_emme_state(
        self,
        state: str,
    ):
        self._overlay.set_state(
            state
        )

    # ======================================================
    # PAINT DE LA BARRA
    # ======================================================

    def paintEvent(self, event):
        del event

        painter = QPainter(
            self
        )

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing,
            True,
        )

        rect = self.rect().adjusted(
            1,
            1,
            -1,
            -1,
        )

        radius = (
            rect.height()
            / 2
        )

        path = QPainterPath()

        path.addRoundedRect(
            rect,
            radius,
            radius,
        )

        # Base blanca translúcida
        painter.fillPath(
            path,
            QColor(
                255,
                255,
                255,
                155,
            ),
        )

        # Tinte lila
        painter.fillPath(
            path,
            QColor(
                147,
                103,
                207,
                18,
            ),
        )

        # Borde
        painter.setPen(
            QColor(
                147,
                103,
                207,
                70,
            )
        )

        painter.drawPath(
            path
        )

        # Reflejo
        reflection = QPainterPath()

        reflection.addRoundedRect(
            rect.adjusted(
                1,
                1,
                -1,
                -int(
                    rect.height()
                    * 0.52
                ),
            ),
            radius,
            radius,
        )

        painter.fillPath(
            reflection,
            QColor(
                255,
                255,
                255,
                40,
            ),
        )

        painter.end()