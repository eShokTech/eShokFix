"""
eShokFix
UI Design Lab

UI/UX-01
Laboratorio visual para probar componentes
sin modificar la aplicación principal.
"""

import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.glass_button import GlassButton
from app.ui.components.glass_card import GlassCard
from app.ui.theme.colors import Colors
from app.ui.theme.spacing import Spacing
from app.ui.theme.theme import Theme
from app.ui.theme.typography import Typography


class DesignLabWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "eShokFix • UI Design Lab"
        )

        self.resize(
            1100,
            720,
        )

        self._build_ui()

    # =========================================================
    # MAIN UI
    # =========================================================

    def _build_ui(self):

        central = QWidget()

        central.setStyleSheet(
            f"""
            QWidget#DesignLab {{
                background-color: {Colors.BACKGROUND};
            }}
            """
        )

        central.setObjectName(
            "DesignLab"
        )

        root = QVBoxLayout(
            central
        )

        root.setContentsMargins(
            40,
            32,
            40,
            32,
        )

        root.setSpacing(
            Spacing.XXL
        )

        # =====================================================
        # HEADER
        # =====================================================

        header = QHBoxLayout()

        title_box = QVBoxLayout()

        title_box.setSpacing(
            Spacing.XS
        )

        title = QLabel(
            "eShokFix"
        )

        title.setFont(
            Typography.display()
        )

        subtitle = QLabel(
            "UI Design Lab"
        )

        subtitle.setFont(
            Typography.body()
        )

        subtitle.setStyleSheet(
            f"""
            color: {Colors.TEXT_SECONDARY};
            """
        )

        title_box.addWidget(
            title
        )

        title_box.addWidget(
            subtitle
        )

        header.addLayout(
            title_box
        )

        header.addStretch()

        lab_badge = QLabel(
            "UI/UX-01"
        )

        lab_badge.setFont(
            Typography.small_medium()
        )

        lab_badge.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        lab_badge.setStyleSheet(
            f"""
            QLabel {{
                background-color: {Colors.BRAND_SOFT};
                color: {Colors.BRAND};
                border: 1px solid {Colors.SELECTED_BORDER};
                border-radius: 16px;
                padding: 7px 14px;
            }}
            """
        )

        header.addWidget(
            lab_badge
        )

        root.addLayout(
            header
        )

        # =====================================================
        # SURFACES
        # =====================================================

        section_title = QLabel(
            "Surfaces"
        )

        section_title.setFont(
            Typography.section()
        )

        root.addWidget(
            section_title
        )

        surfaces = QHBoxLayout()

        surfaces.setSpacing(
            Spacing.XL
        )

        # -----------------------------------------------------
        # Card 1
        # -----------------------------------------------------

        card_one = GlassCard()

        layout_one = QVBoxLayout(
            card_one
        )

        layout_one.setContentsMargins(
            24,
            22,
            24,
            22,
        )

        layout_one.setSpacing(
            Spacing.MD
        )

        label_one = QLabel(
            "Surface"
        )

        label_one.setFont(
            Typography.small_medium()
        )

        label_one.setStyleSheet(
            f"""
            color: {Colors.TEXT_MUTED};
            """
        )

        value_one = QLabel(
            "Glass Card"
        )

        value_one.setFont(
            Typography.title()
        )

        value_one.setStyleSheet(
            f"""
            color: {Colors.TEXT_PRIMARY};
            """
        )

        description_one = QLabel(
            "Base surface with border and depth."
        )

        description_one.setFont(
            Typography.small()
        )

        description_one.setStyleSheet(
            f"""
            color: {Colors.TEXT_SECONDARY};
            """
        )

        description_one.setWordWrap(
            True
        )

        layout_one.addWidget(
            label_one
        )

        layout_one.addWidget(
            value_one
        )

        layout_one.addWidget(
            description_one
        )

        layout_one.addStretch()

        surfaces.addWidget(
            card_one
        )

        # -----------------------------------------------------
        # Card 2
        # -----------------------------------------------------

        card_two = GlassCard()

        layout_two = QVBoxLayout(
            card_two
        )

        layout_two.setContentsMargins(
            24,
            22,
            24,
            22,
        )

        layout_two.setSpacing(
            Spacing.MD
        )

        label_two = QLabel(
            "Selected"
        )

        label_two.setFont(
            Typography.small_medium()
        )

        label_two.setStyleSheet(
            f"""
            color: {Colors.BRAND};
            """
        )

        value_two = QLabel(
            "Active Surface"
        )

        value_two.setFont(
            Typography.title()
        )

        description_two = QLabel(
            "A slightly stronger visual hierarchy."
        )

        description_two.setFont(
            Typography.small()
        )

        description_two.setStyleSheet(
            f"""
            color: {Colors.TEXT_SECONDARY};
            """
        )

        layout_two.addWidget(
            label_two
        )

        layout_two.addWidget(
            value_two
        )

        layout_two.addWidget(
            description_two
        )

        layout_two.addStretch()

        surfaces.addWidget(
            card_two
        )

        root.addLayout(
            surfaces
        )

        # =====================================================
        # INTERACTION
        # =====================================================

        interaction_title = QLabel(
            "Interaction"
        )

        interaction_title.setFont(
            Typography.section()
        )

        root.addWidget(
            interaction_title
        )

        interaction_card = GlassCard()

        interaction_layout = QVBoxLayout(
            interaction_card
        )

        interaction_layout.setContentsMargins(
            24,
            22,
            24,
            22,
        )

        interaction_layout.setSpacing(
            Spacing.LG
        )

        description = QLabel(
            "Hover, press and compare the three button variants."
        )

        description.setFont(
            Typography.body()
        )

        description.setStyleSheet(
            f"""
            color: {Colors.TEXT_SECONDARY};
            """
        )

        buttons = QHBoxLayout()

        buttons.setSpacing(
            Spacing.MD
        )

        primary = GlassButton(
            "Guardar",
            variant=GlassButton.PRIMARY,
        )

        secondary = GlassButton(
            "Editar",
            variant=GlassButton.SECONDARY,
        )

        ghost = GlassButton(
            "Cancelar",
            variant=GlassButton.GHOST,
        )

        buttons.addWidget(
            primary
        )

        buttons.addWidget(
            secondary
        )

        buttons.addWidget(
            ghost
        )

        buttons.addStretch()

        interaction_layout.addWidget(
            description
        )

        interaction_layout.addLayout(
            buttons
        )

        root.addWidget(
            interaction_card
        )

        # =====================================================
        # STATES
        # =====================================================

        states_title = QLabel(
            "Visual hierarchy"
        )

        states_title.setFont(
            Typography.section()
        )

        root.addWidget(
            states_title
        )

        states = QGridLayout()

        states.setHorizontalSpacing(
            Spacing.XL
        )

        states.setVerticalSpacing(
            Spacing.MD
        )

        self._add_state(
            states,
            0,
            0,
            "Primary",
            Colors.BRAND,
            Colors.TEXT_ON_BRAND,
        )

        self._add_state(
            states,
            0,
            1,
            "Success",
            Colors.SUCCESS_SOFT,
            Colors.SUCCESS,
        )

        self._add_state(
            states,
            0,
            2,
            "Warning",
            Colors.WARNING_SOFT,
            Colors.WARNING,
        )

        self._add_state(
            states,
            0,
            3,
            "Error",
            Colors.ERROR_SOFT,
            Colors.ERROR,
        )

        root.addLayout(
            states
        )

        root.addStretch()

        self.setCentralWidget(
            central
        )

    # =========================================================
    # STATE PREVIEW
    # =========================================================

    def _add_state(
        self,
        layout,
        row,
        column,
        text,
        background,
        foreground,
    ):

        frame = QFrame()

        frame.setMinimumHeight(
            54
        )

        frame.setStyleSheet(
            f"""
            QFrame {{
                background-color: {background};
                border: 1px solid {Colors.BORDER};
                border-radius: 14px;
            }}
            """
        )

        frame_layout = QHBoxLayout(
            frame
        )

        frame_layout.setContentsMargins(
            16,
            8,
            16,
            8,
        )

        label = QLabel(
            text
        )

        label.setFont(
            Typography.small_medium()
        )

        label.setStyleSheet(
            f"""
            color: {foreground};
            background: transparent;
            border: none;
            """
        )

        label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        frame_layout.addWidget(
            label
        )

        layout.addWidget(
            frame,
            row,
            column,
        )


def main():

    app = QApplication(
        sys.argv
    )

    Theme.apply(
        app
    )

    window = DesignLabWindow()

    window.show()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()