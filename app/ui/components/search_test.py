import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.search_control import (
    EmmeOverlay,
    SearchControl,
)


class SearchTest(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix - Search Control Lab"
        )

        self.resize(
            1100,
            620,
        )

        canvas = AppCanvas(
            self
        )

        layout = QVBoxLayout(
            canvas
        )

        layout.setContentsMargins(
            70,
            60,
            70,
            60,
        )

        layout.setSpacing(
            14
        )

        # ==================================================
        # TÍTULO
        # ==================================================

        title = QLabel(
            "Search Control"
        )

        title.setStyleSheet(
            """
            QLabel {
                color: #292532;
                font-size: 28px;
                font-weight: 700;
                background: transparent;
            }
            """
        )

        subtitle = QLabel(
            "BurbujasGlass · Search · Emme"
        )

        subtitle.setStyleSheet(
            """
            QLabel {
                color: #6F6879;
                font-size: 12px;
                background: transparent;
            }
            """
        )

        layout.addWidget(
            title
        )

        layout.addWidget(
            subtitle
        )

        layout.addSpacing(
            28
        )

        # ==================================================
        # SEARCH CONTROL
        # ==================================================

        search = SearchControl()

        search.setMinimumWidth(
            520
        )

        search.setMaximumWidth(
            620
        )

        row = QHBoxLayout()

        row.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        row.addWidget(
            search
        )

        row.addStretch()

        layout.addLayout(
            row
        )

        layout.addSpacing(
            24
        )

        # ==================================================
        # ESTADO
        # ==================================================

        state_label = QLabel(
            "Estado actual: Búsqueda"
        )

        state_label.setStyleSheet(
            """
            QLabel {
                color: #958E9F;
                font-size: 11px;
                background: transparent;
            }
            """
        )

        layout.addWidget(
            state_label
        )

        # ==================================================
        # SEPARADOR VISUAL
        # ==================================================

        separator = QLabel()

        separator.setFixedHeight(
            1
        )

        separator.setStyleSheet(
            """
            QLabel {
                background: rgba(147, 103, 207, 35);
            }
            """
        )

        layout.addSpacing(
            18
        )

        layout.addWidget(
            separator
        )

        layout.addSpacing(
            12
        )

        # ==================================================
        # CONTROLES DE PRUEBA
        # ==================================================

        controls_title = QLabel(
            "Estados visuales de Emme"
        )

        controls_title.setStyleSheet(
            """
            QLabel {
                color: #6F6879;
                font-size: 11px;
                font-weight: 600;
                background: transparent;
            }
            """
        )

        layout.addWidget(
            controls_title
        )

        buttons_row = QHBoxLayout()

        buttons_row.setContentsMargins(
            0,
            0,
            0,
            0,
        )

        buttons_row.setSpacing(
            8
        )

        # --------------------------------------------------
        # Botón escuchar
        # --------------------------------------------------

        listen_button = QPushButton(
            "Escuchando"
        )

        listen_button.setFixedHeight(
            34
        )

        listen_button.setStyleSheet(
            """
            QPushButton {
                background: rgba(147, 103, 207, 24);
                color: #633FA0;
                border: 1px solid rgba(147, 103, 207, 65);
                border-radius: 10px;
                padding: 0 16px;
            }

            QPushButton:hover {
                background: rgba(147, 103, 207, 38);
            }

            QPushButton:pressed {
                background: rgba(147, 103, 207, 52);
            }
            """
        )

        # --------------------------------------------------
        # Botón procesando
        # --------------------------------------------------

        processing_button = QPushButton(
            "Procesando"
        )

        processing_button.setFixedHeight(
            34
        )

        processing_button.setStyleSheet(
            """
            QPushButton {
                background: rgba(147, 103, 207, 24);
                color: #633FA0;
                border: 1px solid rgba(147, 103, 207, 65);
                border-radius: 10px;
                padding: 0 16px;
            }

            QPushButton:hover {
                background: rgba(147, 103, 207, 38);
            }

            QPushButton:pressed {
                background: rgba(147, 103, 207, 52);
            }
            """
        )

        # --------------------------------------------------
        # Botón respondiendo
        # --------------------------------------------------

        responding_button = QPushButton(
            "Respondiendo"
        )

        responding_button.setFixedHeight(
            34
        )

        responding_button.setStyleSheet(
            """
            QPushButton {
                background: rgba(147, 103, 207, 24);
                color: #633FA0;
                border: 1px solid rgba(147, 103, 207, 65);
                border-radius: 10px;
                padding: 0 16px;
            }

            QPushButton:hover {
                background: rgba(147, 103, 207, 38);
            }

            QPushButton:pressed {
                background: rgba(147, 103, 207, 52);
            }
            """
        )

        # --------------------------------------------------
        # Botón búsqueda
        # --------------------------------------------------

        search_button = QPushButton(
            "Búsqueda"
        )

        search_button.setFixedHeight(
            34
        )

        search_button.setStyleSheet(
            """
            QPushButton {
                background: rgba(255, 255, 255, 130);
                color: #6F6879;
                border: 1px solid rgba(147, 103, 207, 45);
                border-radius: 10px;
                padding: 0 16px;
            }

            QPushButton:hover {
                background: rgba(255, 255, 255, 175);
            }

            QPushButton:pressed {
                background: rgba(255, 255, 255, 205);
            }
            """
        )

        buttons_row.addWidget(
            listen_button
        )

        buttons_row.addWidget(
            processing_button
        )

        buttons_row.addWidget(
            responding_button
        )

        buttons_row.addWidget(
            search_button
        )

        buttons_row.addStretch()

        layout.addLayout(
            buttons_row
        )

        layout.addStretch()

        # ==================================================
        # FUNCIÓN DE ESTADO
        # ==================================================

        def set_state(
            state,
            text,
        ):
            search.set_emme_state(
                state
            )

            state_label.setText(
                text
            )

        # ==================================================
        # ESTADOS MANUALES
        # ==================================================

        listen_button.clicked.connect(
            lambda: set_state(
                EmmeOverlay.LISTENING,
                "Estado actual: Escuchando",
            )
        )

        processing_button.clicked.connect(
            lambda: set_state(
                EmmeOverlay.PROCESSING,
                "Estado actual: Procesando",
            )
        )

        responding_button.clicked.connect(
            lambda: set_state(
                EmmeOverlay.RESPONDING,
                "Estado actual: Respondiendo",
            )
        )

        search_button.clicked.connect(
            lambda: set_state(
                EmmeOverlay.IDLE,
                "Estado actual: Búsqueda",
            )
        )

        # ==================================================
        # EMME PRINCIPAL
        # ==================================================

        def emme_clicked():
            state_label.setText(
                "Estado actual: Escuchando"
            )

        search.emme_button().clicked.connect(
            emme_clicked
        )

        # ==================================================
        # DETECTAR CUANDO VUELVE A BÚSQUEDA
        # ==================================================

        original_deactivate = (
            search.deactivate_emme
        )

        def deactivate_with_status():
            original_deactivate()

            state_label.setText(
                "Estado actual: Búsqueda"
            )

        search.deactivate_emme = (
            deactivate_with_status
        )


if __name__ == "__main__":
    app = QApplication(
        sys.argv
    )

    window = SearchTest()

    window.show()

    sys.exit(
        app.exec()
    )