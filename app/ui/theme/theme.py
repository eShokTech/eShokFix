"""
eShokFix Design System
Global Theme

UI/UX-01
"""

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from app.ui.theme.colors import Colors
from app.ui.theme.typography import Typography


class Theme:
    """
    Tema visual global de eShokFix.

    Este módulo centraliza la aplicación del sistema visual
    sin mezclar lógica de negocio con presentación.
    """

    @staticmethod
    def apply(app: QApplication) -> None:
        """
        Aplica el tema global de eShokFix a la aplicación.
        """

        app.setStyleSheet(
            f"""
            /* =====================================================
               GLOBAL
               ===================================================== */

            QWidget {{
                background-color: {Colors.BACKGROUND};
                color: {Colors.TEXT_PRIMARY};
                font-family: "{Typography.FONT_FAMILY}";
                font-size: 12px;
            }}

            /* =====================================================
               TEXT
               ===================================================== */

            QLabel {{
                background: transparent;
                color: {Colors.TEXT_PRIMARY};
            }}

            /* =====================================================
               INPUTS
               ===================================================== */

            QLineEdit,
            QTextEdit,
            QPlainTextEdit,
            QComboBox,
            QSpinBox,
            QDoubleSpinBox {{
                background-color: {Colors.SURFACE};
                color: {Colors.TEXT_PRIMARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 7px 10px;
                selection-background-color: {Colors.SELECTED};
                selection-color: {Colors.TEXT_PRIMARY};
            }}

            QLineEdit:hover,
            QTextEdit:hover,
            QPlainTextEdit:hover,
            QComboBox:hover,
            QSpinBox:hover,
            QDoubleSpinBox:hover {{
                border-color: {Colors.BORDER_STRONG};
                background-color: {Colors.SURFACE_SOFT};
            }}

            QLineEdit:focus,
            QTextEdit:focus,
            QPlainTextEdit:focus,
            QComboBox:focus,
            QSpinBox:focus,
            QDoubleSpinBox:focus {{
                border-color: {Colors.BORDER_FOCUS};
            }}

            /* =====================================================
               GLASSUI SPIN BUTTONS
               Flechas numericas pequenas, transparentes y redondeadas.
               ===================================================== */

            QAbstractSpinBox::up-button,
            QAbstractSpinBox::down-button {{
                subcontrol-origin: border;
                subcontrol-position: right;
                width: 18px;
                background: transparent;
                border: 1px solid transparent;
                border-radius: 5px;
                margin: 2px 3px 2px 0;
            }}

            QAbstractSpinBox::up-button {{
                subcontrol-position: right top;
                margin-top: 3px;
                margin-bottom: 0;
            }}

            QAbstractSpinBox::down-button {{
                subcontrol-position: right bottom;
                margin-top: 0;
                margin-bottom: 3px;
            }}

            QAbstractSpinBox::up-button:hover,
            QAbstractSpinBox::down-button:hover {{
                background-color: rgba(124, 92, 230, 28);
                border-color: rgba(124, 92, 230, 70);
            }}

            QAbstractSpinBox::up-button:pressed,
            QAbstractSpinBox::down-button:pressed {{
                background-color: rgba(124, 92, 230, 55);
                border-color: rgba(124, 92, 230, 110);
            }}

            QAbstractSpinBox::up-button:disabled,
            QAbstractSpinBox::down-button:disabled {{
                background: transparent;
                border-color: transparent;
            }}

            /* Indicadores triangulares visibles para los subcontroles. */
            QAbstractSpinBox::up-arrow {{
                width: 0px;
                height: 0px;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-bottom: 5px solid {Colors.PURPLE_400};
            }}

            QAbstractSpinBox::down-arrow {{
                width: 0px;
                height: 0px;
                border-left: 4px solid transparent;
                border-right: 4px solid transparent;
                border-top: 5px solid {Colors.PURPLE_400};
            }}

            QAbstractSpinBox::up-arrow:disabled {{
                border-bottom-color: {Colors.BORDER_STRONG};
            }}

            QAbstractSpinBox::down-arrow:disabled {{
                border-top-color: {Colors.BORDER_STRONG};
            }}

            /* =====================================================
               COMBO BOX
               ===================================================== */

            QComboBox::drop-down {{
                border: none;
                width: 28px;
            }}

            QComboBox QAbstractItemView {{
                background-color: {Colors.SURFACE};
                color: {Colors.TEXT_PRIMARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 10px;
                padding: 4px;
                selection-background-color: {Colors.SELECTED};
                selection-color: {Colors.TEXT_PRIMARY};
            }}

            /* =====================================================
               SCROLLBARS
               ===================================================== */

            QScrollBar:vertical {{
                background: transparent;
                width: 8px;
                margin: 4px 2px 4px 2px;
            }}

            QScrollBar::handle:vertical {{
                background: {Colors.BORDER_STRONG};
                min-height: 32px;
                border-radius: 4px;
            }}

            QScrollBar::handle:vertical:hover {{
                background: {Colors.PURPLE_400};
            }}

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0px;
            }}

            QScrollBar::add-page:vertical,
            QScrollBar::sub-page:vertical {{
                background: transparent;
            }}

            QScrollBar:horizontal {{
                background: transparent;
                height: 8px;
                margin: 2px 4px 2px 4px;
            }}

            QScrollBar::handle:horizontal {{
                background: {Colors.BORDER_STRONG};
                min-width: 32px;
                border-radius: 4px;
            }}

            QScrollBar::handle:horizontal:hover {{
                background: {Colors.PURPLE_400};
            }}

            QScrollBar::add-line:horizontal,
            QScrollBar::sub-line:horizontal {{
                width: 0px;
            }}

            QScrollBar::add-page:horizontal,
            QScrollBar::sub-page:horizontal {{
                background: transparent;
            }}

            /* =====================================================
               TABLES
               ===================================================== */

            QTableWidget,
            QTableView {{
                background-color: {Colors.SURFACE};
                alternate-background-color: {Colors.SURFACE_SOFT};
                color: {Colors.TEXT_PRIMARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 14px;
                gridline-color: {Colors.BORDER_SOFT};
                selection-background-color: {Colors.SELECTED};
                selection-color: {Colors.TEXT_PRIMARY};
            }}

            QHeaderView::section {{
                background-color: {Colors.SURFACE_SOFT};
                color: {Colors.TEXT_SECONDARY};
                border: none;
                border-bottom: 1px solid {Colors.BORDER};
                padding: 8px 10px;
                font-weight: 600;
            }}

            /* =====================================================
               CHECKBOX / RADIO
               ===================================================== */

            QCheckBox,
            QRadioButton {{
                background: transparent;
                color: {Colors.TEXT_PRIMARY};
                spacing: 7px;
            }}

            /* =====================================================
               TOOLTIP
               ===================================================== */

            QToolTip {{
                background-color: {Colors.TEXT_PRIMARY};
                color: {Colors.PURE_WHITE};
                border: none;
                padding: 6px 9px;
                border-radius: 7px;
            }}

            /* =====================================================
               MENU
               ===================================================== */

            QMenu {{
                background-color: {Colors.SURFACE};
                color: {Colors.TEXT_PRIMARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 5px;
            }}

            QMenu::item {{
                padding: 8px 18px;
                border-radius: 7px;
            }}

            QMenu::item:selected {{
                background-color: {Colors.HOVER};
            }}
            """
        )

        app.setFont(
            QFont(
                Typography.FONT_FAMILY,
                12,
            )
        )


__all__ = [
    "Theme",
]