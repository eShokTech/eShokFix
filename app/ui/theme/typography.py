"""
eShokFix Design System
Typography Tokens

UI/UX-01
"""

from PySide6.QtGui import QFont


class Typography:
    """
    Sistema tipográfico centralizado de eShokFix.

    Los métodos devuelven QFont nuevos para que cada
    componente pueda modificarlos sin afectar a los demás.
    """

    FONT_FAMILY = "Segoe UI"

    @classmethod
    def _font(
        cls,
        size: int,
        weight: int = QFont.Weight.Normal,
    ) -> QFont:
        font = QFont(
            cls.FONT_FAMILY,
            size,
        )

        font.setWeight(
            weight
        )

        return font

    @classmethod
    def display(cls) -> QFont:
        return cls._font(
            28,
            QFont.Weight.Bold,
        )

    @classmethod
    def title(cls) -> QFont:
        return cls._font(
            22,
            QFont.Weight.Bold,
        )

    @classmethod
    def section(cls) -> QFont:
        return cls._font(
            15,
            QFont.Weight.DemiBold,
        )

    @classmethod
    def body(cls) -> QFont:
        return cls._font(
            12,
            QFont.Weight.Normal,
        )

    @classmethod
    def body_medium(cls) -> QFont:
        return cls._font(
            12,
            QFont.Weight.Medium,
        )

    @classmethod
    def body_semibold(cls) -> QFont:
        return cls._font(
            12,
            QFont.Weight.DemiBold,
        )

    @classmethod
    def small(cls) -> QFont:
        return cls._font(
            11,
            QFont.Weight.Normal,
        )

    @classmethod
    def small_medium(cls) -> QFont:
        return cls._font(
            11,
            QFont.Weight.Medium,
        )

    @classmethod
    def caption(cls) -> QFont:
        return cls._font(
            10,
            QFont.Weight.Normal,
        )

    @classmethod
    def caption_bold(cls) -> QFont:
        return cls._font(
            10,
            QFont.Weight.Bold,
        )


__all__ = [
    "Typography",
]