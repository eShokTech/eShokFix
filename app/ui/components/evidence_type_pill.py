from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QPainter, QPainterPath
from PySide6.QtWidgets import QSizePolicy, QWidget


class EvidenceTypePill(QWidget):
    """Píldora Glass animada para visualizar el tipo de evidencia."""

    _STYLES = {
        "RECEPCIÓN": {
            "background": (232, 242, 252, 220),
            "border": (89, 137, 190, 115),
            "text": (54, 96, 146, 255),
            "accent": (74, 137, 205, 220),
            "mode": "scan",
        },
        "DAÑO INICIAL": {
            "background": (252, 235, 235, 220),
            "border": (199, 99, 99, 115),
            "text": (153, 65, 65, 255),
            "accent": (205, 74, 74, 220),
            "mode": "pulse",
        },
        "DIAGNÓSTICO": {
            "background": (252, 245, 226, 220),
            "border": (207, 158, 63, 115),
            "text": (148, 105, 37, 255),
            "accent": (218, 159, 48, 220),
            "mode": "blink",
        },
        "PROCESO": {
            "background": (244, 237, 251, 220),
            "border": (145, 105, 204, 115),
            "text": (99, 63, 160, 255),
            "accent": (135, 88, 205, 220),
            "mode": "orbit",
        },
        "REPARACIÓN TERMINADA": {
            "background": (232, 247, 238, 220),
            "border": (74, 166, 111, 115),
            "text": (46, 124, 78, 255),
            "accent": (61, 173, 102, 220),
            "mode": "spark",
        },
        "ENTREGA": {
            "background": (231, 247, 247, 220),
            "border": (72, 164, 167, 115),
            "text": (42, 116, 119, 255),
            "accent": (55, 174, 177, 220),
            "mode": "wave",
        },
        "OTRO": {
            "background": (242, 241, 245, 220),
            "border": (151, 147, 162, 105),
            "text": (88, 83, 99, 255),
            "accent": (126, 119, 141, 190),
            "mode": "soft",
        },
    }

    def __init__(self, evidence_type="", parent=None):
        super().__init__(parent)
        self._type = str(evidence_type or "OTRO").strip().upper()
        self._phase = 0.0

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setFixedHeight(32)
        self._update_size()

        self._timer = QTimer(self)
        self._timer.setInterval(45)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    def _style(self):
        return self._STYLES.get(self._type, self._STYLES["OTRO"])

    def _font(self):
        font = QFont("Segoe UI", 10)
        font.setWeight(QFont.Weight.DemiBold)
        return font

    def _update_size(self):
        metrics = QFontMetrics(self._font())
        text_width = metrics.horizontalAdvance(self._type)
        self.setFixedWidth(max(96, text_width + 42))

    def set_type(self, evidence_type):
        self._type = str(evidence_type or "OTRO").strip().upper()
        self._update_size()
        self.update()

    def type(self):
        return self._type

    def _tick(self):
        self._phase = (self._phase + 0.055) % 1.0
        self.update()

    def _draw_indicator(self, painter, style, rect):
        center_y = rect.center().y()
        x = rect.left() + 13
        mode = style["mode"]
        accent = style["accent"]

        if mode == "scan":
            offset = int((self._phase * 13) % 13)
            painter.setPen(QColor(*accent))
            painter.drawLine(x + offset, center_y - 5, x + offset, center_y + 5)
            painter.drawLine(x, center_y, x + 12, center_y)

        elif mode == "pulse":
            pulse = 2.0 + 2.0 * (0.5 + 0.5 * __import__("math").sin(self._phase * 6.283185))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(*accent))
            painter.drawEllipse(x - pulse / 2, center_y - pulse / 2, pulse, pulse)

        elif mode == "blink":
            alpha = int(90 + 165 * (0.5 + 0.5 * __import__("math").sin(self._phase * 6.283185)))
            color = QColor(*accent)
            color.setAlpha(alpha)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawEllipse(x - 3, center_y - 3, 6, 6)

        elif mode == "orbit":
            import math
            angle = self._phase * 6.283185
            ox = x + int(math.cos(angle) * 5)
            oy = center_y + int(math.sin(angle) * 5)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(*accent))
            painter.drawEllipse(ox - 2, oy - 2, 4, 4)
            painter.setPen(QColor(*accent))
            painter.drawEllipse(x - 6, center_y - 6, 12, 12)

        elif mode == "spark":
            import math
            alpha = int(120 + 100 * (0.5 + 0.5 * math.sin(self._phase * 12.566)))
            color = QColor(*accent)
            color.setAlpha(alpha)
            painter.setPen(color)
            painter.drawLine(x - 5, center_y, x + 5, center_y)
            painter.drawLine(x, center_y - 5, x, center_y + 5)
            painter.drawLine(x - 3, center_y - 3, x + 3, center_y + 3)
            painter.drawLine(x - 3, center_y + 3, x + 3, center_y - 3)

        elif mode == "wave":
            import math
            painter.setPen(QColor(*accent))
            for index in range(3):
                phase = self._phase * 6.283185 + index * 1.7
                height = int(3 + 3 * (0.5 + 0.5 * math.sin(phase)))
                painter.drawLine(x + index * 4, center_y - height, x + index * 4, center_y + height)

        else:
            painter.setPen(QColor(*accent))
            painter.drawEllipse(x - 3, center_y - 3, 6, 6)

    def paintEvent(self, event):
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        style = self._style()
        rect = self.rect().adjusted(1, 1, -1, -1)
        radius = rect.height() / 2

        path = QPainterPath()
        path.addRoundedRect(rect, radius, radius)
        painter.fillPath(path, QColor(*style["background"]))
        painter.setPen(QColor(*style["border"]))
        painter.drawPath(path)

        reflection = rect.adjusted(1, 1, -1, -int(rect.height() * 0.48))
        reflection_path = QPainterPath()
        reflection_path.addRoundedRect(reflection, radius, radius)
        painter.fillPath(reflection_path, QColor(255, 255, 255, 34))

        self._draw_indicator(painter, style, rect)

        painter.setFont(self._font())
        painter.setPen(QColor(*style["text"]))
        text_rect = rect.adjusted(28, 0, -12, 0)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self._type)

        painter.end()
