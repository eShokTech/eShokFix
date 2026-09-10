import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QScrollArea,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.app_canvas import AppCanvas
from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.components.glass_combo_box import GlassComboBox
from app.ui.components.glass_date_picker import GlassDatePicker
from app.ui.components.glass_input import GlassInput
from app.ui.components.glass_selection import (
    GlassCheckBox,
    GlassRadioButton,
    GlassToggle,
)
from app.ui.components.glass_table import GlassTable


class GlassVisualLab(QMainWindow):
    """
    Laboratorio visual maestro de eShokFix.

    El objetivo de este laboratorio es comparar todos los
    componentes dentro del mismo ambiente Glass original.

    No modifica la UI principal de eShokFix.
    """

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • Glass Visual Lab"
        )

        self.resize(
            1180,
            780,
        )

        self._build_ui()

    # =========================================================
    # UI
    # =========================================================

    def _build_ui(self):

        canvas = AppCanvas(self)

        self.setCentralWidget(canvas)

        root = QVBoxLayout(canvas)

        root.setContentsMargins(
            58,
            44,
            58,
            42,
        )

        root.setSpacing(
            22
        )

        # -----------------------------------------------------
        # Header
        # -----------------------------------------------------

        header = QVBoxLayout()

        header.setSpacing(
            4
        )

        title = QLabel(
            "eShokFix"
        )

        title.setFont(
            QFont(
                "Segoe UI",
                28,
                QFont.Weight.Bold,
            )
        )

        title.setStyleSheet(
            """
            QLabel {
                color: #30263A;
                background: transparent;
            }
            """
        )

        subtitle = QLabel(
            "Glass Visual Lab • superficies • interacción • profundidad"
        )

        subtitle.setFont(
            QFont(
                "Segoe UI",
                12,
                QFont.Weight.Normal,
            )
        )

        subtitle.setStyleSheet(
            """
            QLabel {
                color: #766B80;
                background: transparent;
            }
            """
        )

        header.addWidget(
            title
        )

        header.addWidget(
            subtitle
        )

        root.addLayout(
            header
        )

        # -----------------------------------------------------
        # Scroll area
        # -----------------------------------------------------

        scroll = QScrollArea()

        scroll.setWidgetResizable(
            True
        )

        scroll.setFrameShape(
            QFrame.Shape.NoFrame
        )

        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        scroll.setStyleSheet(
            """
            QScrollArea {
                background: transparent;
                border: none;
            }

            QScrollArea > QWidget > QWidget {
                background: transparent;
            }
            """
        )

        content = QWidget()

        content.setStyleSheet(
            """
            QWidget {
                background: transparent;
            }
            """
        )

        content_layout = QVBoxLayout(
            content
        )

        content_layout.setContentsMargins(
            2,
            2,
            10,
            18,
        )

        content_layout.setSpacing(
            22
        )

        scroll.setWidget(
            content
        )

        root.addWidget(
            scroll,
            1,
        )

        # =====================================================
        # BLOQUE 1
        # Componentes básicos
        # =====================================================

        basic_row = QHBoxLayout()

        basic_row.setSpacing(
            22
        )

        # -----------------------------------------------------
        # Card: Inputs
        # -----------------------------------------------------

        input_card = GlassCard(
            tint="soft",
            radius=26,
            shadow=True,
        )

        input_layout = QVBoxLayout(
            input_card
        )

        input_layout.setContentsMargins(
            28,
            26,
            28,
            28,
        )

        input_layout.setSpacing(
            12
        )

        input_eyebrow = self._eyebrow(
            "INPUT"
        )

        input_title = self._title(
            "GlassInput"
        )

        input_text = QLabel(
            "Entrada de texto con superficie translúcida."
        )

        input_text.setStyleSheet(
            self._soft_text_style()
        )

        name_label = self._field_label(
            "Cliente"
        )

        client_input = GlassInput()

        client_input.setPlaceholderText(
            "Nombre del cliente"
        )

        phone_label = self._field_label(
            "Teléfono"
        )

        phone_input = GlassInput()

        phone_input.setPlaceholderText(
            "Número de teléfono"
        )

        input_layout.addWidget(
            input_eyebrow
        )

        input_layout.addWidget(
            input_title
        )

        input_layout.addWidget(
            input_text
        )

        input_layout.addSpacing(
            5
        )

        input_layout.addWidget(
            name_label
        )

        input_layout.addWidget(
            client_input
        )

        input_layout.addWidget(
            phone_label
        )

        input_layout.addWidget(
            phone_input
        )

        basic_row.addWidget(
            input_card,
            1,
        )

        # -----------------------------------------------------
        # Card: Buttons
        # -----------------------------------------------------

        button_card = GlassCard(
            tint="purple",
            radius=26,
            shadow=True,
        )

        button_layout = QVBoxLayout(
            button_card
        )

        button_layout.setContentsMargins(
            28,
            26,
            28,
            28,
        )

        button_layout.setSpacing(
            12
        )

        button_layout.addWidget(
            self._eyebrow(
                "INTERACTION"
            )
        )

        button_layout.addWidget(
            self._title(
                "GlassButton"
            )
        )

        button_description = QLabel(
            "La referencia de profundidad e interacción original."
        )

        button_description.setWordWrap(
            True
        )

        button_description.setStyleSheet(
            self._soft_text_style()
        )

        button_layout.addWidget(
            button_description
        )

        button_layout.addSpacing(
            5
        )

        save_button = GlassButton(
            "Guardar",
            variant=GlassButton.PRIMARY,
        )

        edit_button = GlassButton(
            "Editar",
            variant=GlassButton.SECONDARY,
        )

        cancel_button = GlassButton(
            "Cancelar",
            variant=GlassButton.GHOST,
        )

        button_layout.addWidget(
            save_button
        )

        button_layout.addWidget(
            edit_button
        )

        button_layout.addWidget(
            cancel_button
        )

        button_layout.addStretch()

        basic_row.addWidget(
            button_card,
            1,
        )

        content_layout.addLayout(
            basic_row
        )

        # =====================================================
        # BLOQUE 2
        # Selección + ComboBox + DatePicker
        # =====================================================

        controls_card = GlassCard(
            tint="clear",
            radius=26,
            shadow=True,
        )

        controls_layout = QVBoxLayout(
            controls_card
        )

        controls_layout.setContentsMargins(
            28,
            26,
            28,
            28,
        )

        controls_layout.setSpacing(
            16
        )

        controls_layout.addWidget(
            self._eyebrow(
                "SPECIAL CONTROLS"
            )
        )

        controls_layout.addWidget(
            self._title(
                "Selección y captura"
            )
        )

        controls_grid = QGridLayout()

        controls_grid.setHorizontalSpacing(
            24
        )

        controls_grid.setVerticalSpacing(
            12
        )

        # -----------------------------------------------------
        # ComboBox
        # -----------------------------------------------------

        combo_label = self._field_label(
            "Técnico"
        )

        technician = GlassComboBox()

        technician.setPlaceholderText(
            "Seleccionar técnico"
        )

        technician.addItems(
            [
                "Alexis",
                "Técnico 01",
                "Técnico 02",
            ]
        )

        brand_label = self._field_label(
            "Marca"
        )

        brand = GlassComboBox()

        brand.setPlaceholderText(
            "Seleccionar marca"
        )

        brand.addItems(
            [
                "Apple",
                "Samsung",
                "Motorola",
                "Xiaomi",
            ]
        )

        # -----------------------------------------------------
        # DatePicker
        # -----------------------------------------------------

        reception_label = self._field_label(
            "Recepción"
        )

        reception = GlassDatePicker()

        delivery_label = self._field_label(
            "Entrega"
        )

        delivery = GlassDatePicker()

        controls_grid.addWidget(
            combo_label,
            0,
            0,
        )

        controls_grid.addWidget(
            brand_label,
            0,
            1,
        )

        controls_grid.addWidget(
            reception_label,
            0,
            2,
        )

        controls_grid.addWidget(
            technician,
            1,
            0,
        )

        controls_grid.addWidget(
            brand,
            1,
            1,
        )

        controls_grid.addWidget(
            reception,
            1,
            2,
        )

        controls_grid.addWidget(
            delivery_label,
            2,
            0,
        )

        controls_grid.addWidget(
            delivery,
            3,
            0,
        )

        # -----------------------------------------------------
        # Selection
        # -----------------------------------------------------

        selection_box = QVBoxLayout()

        selection_box.setSpacing(
            5
        )

        selection_box.addWidget(
            self._field_label(
                "Selección"
            )
        )

        checkbox = GlassCheckBox()

        checkbox.setText(
            "Equipo recibido"
        )

        radio = GlassRadioButton()

        radio.setText(
            "Prioridad normal"
        )

        radio.setChecked(
            True
        )

        toggle = GlassToggle()

        toggle.setText(
            "Notificación activa"
        )

        toggle.setChecked(
            True
        )

        selection_box.addWidget(
            checkbox
        )

        selection_box.addWidget(
            radio
        )

        selection_box.addWidget(
            toggle
        )

        controls_grid.addLayout(
            selection_box,
            1,
            3,
            3,
            1,
        )

        controls_layout.addLayout(
            controls_grid
        )

        content_layout.addWidget(
            controls_card
        )

        # =====================================================
        # BLOQUE 3
        # Servicio en proceso
        # =====================================================

        service_row = QHBoxLayout()

        service_row.setSpacing(
            22
        )

        service_card = GlassCard(
            tint="soft",
            radius=26,
            shadow=True,
        )

        service_layout = QVBoxLayout(
            service_card
        )

        service_layout.setContentsMargins(
            30,
            28,
            30,
            30,
        )

        service_layout.setSpacing(
            14
        )

        service_layout.addWidget(
            self._eyebrow(
                "SERVICES"
            )
        )

        service_layout.addWidget(
            self._title(
                "Servicio en proceso",
                size=21,
            )
        )

        service_description = QLabel(
            "Samsung Galaxy A16 5G\n"
            "Cambio de pantalla • Diagnóstico confirmado"
        )

        service_description.setStyleSheet(
            """
            QLabel {
                color: #71667A;
                background: transparent;
                font-size: 12px;
            }
            """
        )

        service_layout.addWidget(
            service_description
        )

        service_layout.addSpacing(
            4
        )

        status_row = QHBoxLayout()

        status_row.setSpacing(
            8
        )

        status_row.addWidget(
            self._status(
                "RECIBIDO",
                "green",
            )
        )

        status_row.addWidget(
            self._status(
                "EN PROCESO",
                "purple",
            )
        )

        status_row.addWidget(
            self._status(
                "ENTREGADO",
                "done",
            )
        )

        status_row.addStretch()

        service_layout.addLayout(
            status_row
        )

        service_layout.addStretch()

        service_buttons = QHBoxLayout()

        service_buttons.setSpacing(
            10
        )

        service_buttons.addWidget(
            GlassButton(
                "Guardar",
                variant=GlassButton.PRIMARY,
            )
        )

        service_buttons.addWidget(
            GlassButton(
                "Ver expediente",
                variant=GlassButton.SECONDARY,
            )
        )

        service_layout.addLayout(
            service_buttons
        )

        service_row.addWidget(
            service_card,
            2,
        )

        # -----------------------------------------------------
        # Interaction card
        # -----------------------------------------------------

        interaction_card = GlassCard(
            tint="purple",
            radius=26,
            shadow=True,
        )

        interaction_layout = QVBoxLayout(
            interaction_card
        )

        interaction_layout.setContentsMargins(
            28,
            28,
            28,
            28,
        )

        interaction_layout.setSpacing(
            14
        )

        interaction_layout.addWidget(
            self._eyebrow(
                "GLASS"
            )
        )

        interaction_layout.addWidget(
            self._title(
                "Interacción",
                size=18,
            )
        )

        interaction_text = QLabel(
            "Pasa el cursor, enfoca los controles y presiona los botones.\n"
            "La superficie debe sentirse viva sin volverse ruidosa."
        )

        interaction_text.setWordWrap(
            True
        )

        interaction_text.setStyleSheet(
            self._soft_text_style()
        )

        interaction_layout.addWidget(
            interaction_text
        )

        interaction_layout.addSpacing(
            8
        )

        interaction_layout.addWidget(
            GlassButton(
                "Acción principal",
                variant=GlassButton.PRIMARY,
            )
        )

        interaction_layout.addWidget(
            GlassButton(
                "Acción secundaria",
                variant=GlassButton.GHOST,
            )
        )

        interaction_layout.addStretch()

        service_row.addWidget(
            interaction_card,
            1,
        )

        content_layout.addLayout(
            service_row
        )

        # =====================================================
        # BLOQUE 4
        # Tabla
        # =====================================================

        table_card = GlassCard(
            tint="soft",
            radius=26,
            shadow=True,
        )

        table_layout = QVBoxLayout(
            table_card
        )

        table_layout.setContentsMargins(
            28,
            26,
            28,
            28,
        )

        table_layout.setSpacing(
            12
        )

        table_layout.addWidget(
            self._eyebrow(
                "DATA"
            )
        )

        table_layout.addWidget(
            self._title(
                "Glass Table"
            )
        )

        table_hint = QLabel(
            "Tabla original • hover morado • reflejo dinámico"
        )

        table_hint.setStyleSheet(
            self._soft_text_style()
        )

        table_layout.addWidget(
            table_hint
        )

        table = GlassTable()

        table.setColumnCount(
            4
        )

        table.setRowCount(
            5
        )

        table.setHorizontalHeaderLabels(
            [
                "Servicio",
                "Cliente",
                "Estado",
                "Pendiente",
            ]
        )

        rows = [
            (
                "Cambio de pantalla",
                "Juan Pérez",
                "RECIBIDO",
                "$850",
            ),
            (
                "Centro de carga",
                "María López",
                "EN PROCESO",
                "$350",
            ),
            (
                "Batería",
                "Carlos García",
                "ENTREGADO",
                "Liquidado",
            ),
            (
                "Mantenimiento",
                "Ana Torres",
                "RECIBIDO",
                "$250",
            ),
            (
                "Cambio de pantalla",
                "Luis Martínez",
                "EN PROCESO",
                "$700",
            ),
        ]

        for row_index, row_data in enumerate(
            rows
        ):

            for column_index, value in enumerate(
                row_data
            ):

                item = QTableWidgetItem(
                    value
                )

                item.setTextAlignment(
                    Qt.AlignmentFlag.AlignLeft
                    | Qt.AlignmentFlag.AlignVCenter
                )

                table.setItem(
                    row_index,
                    column_index,
                    item,
                )

        table.setMinimumHeight(
            270
        )

        table_layout.addWidget(
            table
        )

        content_layout.addWidget(
            table_card
        )

        # =====================================================
        # Footer
        # =====================================================

        footer = GlassCard(
            tint="clear",
            radius=20,
            shadow=True,
        )

        footer_layout = QHBoxLayout(
            footer
        )

        footer_layout.setContentsMargins(
            22,
            12,
            22,
            12,
        )

        footer_label = QLabel(
            "NORMAL  •  HOVER  •  PRESS  •  FOCUS  •  ACTIVE"
        )

        footer_label.setFont(
            QFont(
                "Segoe UI",
                10,
                QFont.Weight.DemiBold,
            )
        )

        footer_label.setStyleSheet(
            """
            QLabel {
                color: #806C91;
                background: transparent;
            }
            """
        )

        footer_layout.addWidget(
            footer_label
        )

        footer_layout.addStretch()

        footer_note = QLabel(
            "Visual QA • Sin modificar la UI principal"
        )

        footer_note.setStyleSheet(
            self._soft_text_style()
        )

        footer_layout.addWidget(
            footer_note
        )

        content_layout.addWidget(
            footer
        )

    # =========================================================
    # Helpers
    # =========================================================

    def _eyebrow(
        self,
        text,
    ):

        label = QLabel(
            text
        )

        label.setFont(
            QFont(
                "Segoe UI",
                10,
                QFont.Weight.Bold,
            )
        )

        label.setStyleSheet(
            """
            QLabel {
                color: #8C65B5;
                background: transparent;
            }
            """
        )

        return label

    def _title(
        self,
        text,
        size=20,
    ):

        label = QLabel(
            text
        )

        label.setFont(
            QFont(
                "Segoe UI",
                size,
                QFont.Weight.Bold,
            )
        )

        label.setStyleSheet(
            """
            QLabel {
                color: #33283C;
                background: transparent;
            }
            """
        )

        return label

    def _field_label(
        self,
        text,
    ):

        label = QLabel(
            text
        )

        label.setFont(
            QFont(
                "Segoe UI",
                10,
                QFont.Weight.DemiBold,
            )
        )

        label.setStyleSheet(
            """
            QLabel {
                color: #756C7B;
                background: transparent;
            }
            """
        )

        return label

    def _soft_text_style(
        self,
    ):

        return """
            QLabel {
                color: #766A80;
                background: transparent;
                font-size: 11px;
            }
        """

    def _status(
        self,
        text,
        kind,
    ):

        label = QLabel(
            f"  {text}  "
        )

        label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        label.setFixedHeight(
            28
        )

        label.setFont(
            QFont(
                "Segoe UI",
                10,
                QFont.Weight.DemiBold,
            )
        )

        if kind == "green":

            label.setStyleSheet(
                """
                QLabel {
                    color: #3E8654;
                    background: rgba(102, 190, 128, 35);
                    border: 1px solid rgba(102, 190, 128, 80);
                    border-radius: 14px;
                    padding-left: 8px;
                    padding-right: 8px;
                }
                """
            )

        elif kind == "done":

            label.setStyleSheet(
                """
                QLabel {
                    color: #7044A4;
                    background: rgba(139, 88, 199, 50);
                    border: 1px solid rgba(139, 88, 199, 95);
                    border-radius: 14px;
                    padding-left: 8px;
                    padding-right: 8px;
                }
                """
            )

        else:

            label.setStyleSheet(
                """
                QLabel {
                    color: #694B88;
                    background: rgba(190, 158, 222, 90);
                    border: 1px solid rgba(159, 121, 198, 85);
                    border-radius: 14px;
                    padding-left: 8px;
                    padding-right: 8px;
                }
                """
            )

        return label


def main():

    app = QApplication.instance()

    if app is None:
        app = QApplication(
            sys.argv
        )

    window = GlassVisualLab()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()