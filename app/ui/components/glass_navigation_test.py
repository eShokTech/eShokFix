import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QHBoxLayout,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_navigation import GlassNavigation


class GlassNavigationTest(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • Navigation Shell Lab"
        )

        self.resize(
            1240,
            720,
        )

        canvas = AppCanvas(self)

        root = QVBoxLayout(canvas)

        root.setContentsMargins(
            38,
            30,
            38,
            38,
        )

        root.setSpacing(18)

        # =====================================================
        # TOP SHELL
        # =====================================================

        shell = GlassCard(
            tint="soft",
            radius=24,
            shadow=True,
        )

        shell_layout = QHBoxLayout(shell)

        shell_layout.setContentsMargins(
            18,
            10,
            14,
            10,
        )

        shell_layout.setSpacing(12)

        # -----------------------------------------------------
        # LOGO
        # -----------------------------------------------------

        logo = QLabel(
            "eShokFix"
        )

        logo.setFixedWidth(112)

        logo.setStyleSheet(
            """
            QLabel {
                color: #34263D;
                font-size: 18px;
                font-weight: 800;
            }
            """
        )

        shell_layout.addWidget(logo)

        # -----------------------------------------------------
        # MAIN NAVIGATION
        # -----------------------------------------------------

        navigation = GlassNavigation()

        navigation.addItem(
            "Inicio",
            "⌂",
        )

        navigation.addItem(
            "Clientes",
            "♙",
        )

        navigation.addItem(
            "Servicios",
            "▣",
        )

        navigation.addItem(
            "Caja",
            "$",
        )

        navigation.setCurrentIndex(0)

        shell_layout.addWidget(
            navigation,
            0,
            Qt.AlignVCenter,
        )

        # -----------------------------------------------------
        # SPACE
        # -----------------------------------------------------

        shell_layout.addStretch()

        # -----------------------------------------------------
        # EMME SEARCH PLACEHOLDER
        # -----------------------------------------------------

        emme = GlassCard(
            tint="clear",
            radius=19,
            shadow=False,
        )

        emme.setFixedSize(
            220,
            38,
        )

        emme_layout = QHBoxLayout(emme)

        emme_layout.setContentsMargins(
            14,
            0,
            14,
            0,
        )

        emme_label = QLabel(
            "⌕  Buscar con Emme"
        )

        emme_label.setStyleSheet(
            """
            QLabel {
                color: #8A7E91;
                font-size: 11px;
                font-weight: 500;
            }
            """
        )

        emme_layout.addWidget(
            emme_label
        )

        shell_layout.addWidget(
            emme
        )

        # -----------------------------------------------------
        # SETTINGS ISLAND
        # -----------------------------------------------------

        settings = GlassCard(
            tint="clear",
            radius=19,
            shadow=False,
        )

        settings.setFixedSize(
            40,
            38,
        )

        settings_layout = QVBoxLayout(
            settings
        )

        settings_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        settings_label = QLabel(
            "⚙"
        )

        settings_label.setAlignment(
            Qt.AlignCenter
        )

        settings_label.setStyleSheet(
            """
            QLabel {
                color: #6D6174;
                font-size: 17px;
            }
            """
        )

        settings_layout.addWidget(
            settings_label
        )

        shell_layout.addWidget(
            settings
        )

        # -----------------------------------------------------
        # USER
        # -----------------------------------------------------

        user = GlassCard(
            tint="clear",
            radius=19,
            shadow=False,
        )

        user.setFixedSize(
            40,
            38,
        )

        user_layout = QVBoxLayout(
            user
        )

        user_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        user_label = QLabel(
            "●"
        )

        user_label.setAlignment(
            Qt.AlignCenter
        )

        user_label.setStyleSheet(
            """
            QLabel {
                color: #8B58C7;
                font-size: 17px;
            }
            """
        )

        user_layout.addWidget(
            user_label
        )

        shell_layout.addWidget(
            user
        )

        root.addWidget(
            shell
        )

        # =====================================================
        # DASHBOARD AREA
        # =====================================================

        content = GlassCard(
            tint="soft",
            radius=28,
            shadow=True,
        )

        content_layout = QVBoxLayout(
            content
        )

        content_layout.setContentsMargins(
            38,
            34,
            38,
            38,
        )

        content_layout.setSpacing(8)

        eyebrow = QLabel(
            "INICIO"
        )

        eyebrow.setStyleSheet(
            """
            QLabel {
                color: #8B58C7;
                font-size: 10px;
                font-weight: 700;
                letter-spacing: 1.2px;
            }
            """
        )

        title = QLabel(
            "Resumen de tu taller"
        )

        title.setStyleSheet(
            """
            QLabel {
                color: #34263D;
                font-size: 30px;
                font-weight: 750;
            }
            """
        )

        description = QLabel(
            "Una vista rápida de lo que está pasando hoy."
        )

        description.setStyleSheet(
            """
            QLabel {
                color: #817684;
                font-size: 13px;
                font-weight: 500;
            }
            """
        )

        content_layout.addWidget(
            eyebrow
        )

        content_layout.addWidget(
            title
        )

        content_layout.addWidget(
            description
        )

        content_layout.addSpacing(
            24
        )

        # =====================================================
        # METRICS
        # =====================================================

        metrics = QHBoxLayout()

        metrics.setSpacing(14)

        metric_data = [
            (
                "Servicios activos",
                "24",
            ),
            (
                "Pendientes",
                "8",
            ),
            (
                "Ingresos",
                "$12,450",
            ),
        ]

        for label_text, value_text in metric_data:

            metric = GlassCard(
                tint="clear",
                radius=20,
                shadow=False,
            )

            metric_layout = QVBoxLayout(
                metric
            )

            metric_layout.setContentsMargins(
                22,
                18,
                22,
                18,
            )

            metric_layout.setSpacing(5)

            label = QLabel(
                label_text
            )

            label.setStyleSheet(
                """
                QLabel {
                    color: #817684;
                    font-size: 11px;
                    font-weight: 600;
                }
                """
            )

            value = QLabel(
                value_text
            )

            value.setStyleSheet(
                """
                QLabel {
                    color: #34263D;
                    font-size: 23px;
                    font-weight: 750;
                }
                """
            )

            metric_layout.addWidget(
                label
            )

            metric_layout.addWidget(
                value
            )

            metrics.addWidget(
                metric
            )

        content_layout.addLayout(
            metrics
        )

        content_layout.addSpacing(
            14
        )

        # =====================================================
        # LOWER CARDS
        # =====================================================

        lower = QHBoxLayout()

        lower.setSpacing(14)

        activity = GlassCard(
            tint="clear",
            radius=20,
            shadow=False,
        )

        activity_layout = QVBoxLayout(
            activity
        )

        activity_layout.setContentsMargins(
            22,
            20,
            22,
            20,
        )

        activity_title = QLabel(
            "Actividad"
        )

        activity_title.setStyleSheet(
            """
            QLabel {
                color: #34263D;
                font-size: 15px;
                font-weight: 700;
            }
            """
        )

        activity_text = QLabel(
            "Área reservada para la actividad "
            "principal del taller."
        )

        activity_text.setStyleSheet(
            """
            QLabel {
                color: #8B7E8F;
                font-size: 12px;
            }
            """
        )

        activity_layout.addWidget(
            activity_title
        )

        activity_layout.addSpacing(
            8
        )

        activity_layout.addWidget(
            activity_text
        )

        activity_layout.addStretch()

        recent = GlassCard(
            tint="clear",
            radius=20,
            shadow=False,
        )

        recent_layout = QVBoxLayout(
            recent
        )

        recent_layout.setContentsMargins(
            22,
            20,
            22,
            20,
        )

        recent_title = QLabel(
            "Actividad reciente"
        )

        recent_title.setStyleSheet(
            """
            QLabel {
                color: #34263D;
                font-size: 15px;
                font-weight: 700;
            }
            """
        )

        recent_text = QLabel(
            "Los eventos recientes aparecerán aquí."
        )

        recent_text.setStyleSheet(
            """
            QLabel {
                color: #8B7E8F;
                font-size: 12px;
            }
            """
        )

        recent_layout.addWidget(
            recent_title
        )

        recent_layout.addSpacing(
            8
        )

        recent_layout.addWidget(
            recent_text
        )

        recent_layout.addStretch()

        lower.addWidget(
            activity,
            2,
        )

        lower.addWidget(
            recent,
            1,
        )

        content_layout.addLayout(
            lower
        )

        content_layout.addStretch()

        root.addWidget(
            content,
            1,
        )

        # =====================================================
        # NAVIGATION INTERACTION
        # =====================================================

        for index, item in enumerate(
            navigation.items()
        ):
            item.toggled.connect(
                lambda checked, i=index:
                self._selection_changed(
                    checked,
                    i,
                    title,
                    eyebrow,
                )
            )

    def _selection_changed(
        self,
        checked,
        index,
        title,
        eyebrow,
    ):
        if not checked:
            return

        item = self.sender()

        if item is None:
            return

        title.setText(
            item.text()
        )

        eyebrow.setText(
            item.text().upper()
        )


if __name__ == "__main__":
    app = QApplication(
        sys.argv
    )

    window = GlassNavigationTest()

    window.show()

    sys.exit(
        app.exec()
    )