"""
eShokFix Design System
Color Tokens

UI/UX-01
Sistema visual base de eShokFix.

Los colores están organizados por función,
no por componente. Los componentes consumen
estos tokens para mantener una identidad visual
consistente en toda la aplicación.
"""


class Colors:
    # =========================================================
    # BRAND
    # =========================================================

    PURPLE_50 = "#FAF8FE"
    PURPLE_100 = "#F4EFFB"
    PURPLE_200 = "#E9DFF7"
    PURPLE_300 = "#D8C7EF"
    PURPLE_400 = "#B99DDF"
    PURPLE_500 = "#9367CF"
    PURPLE_600 = "#7850B8"
    PURPLE_700 = "#633FA0"
    PURPLE_800 = "#503383"
    PURPLE_900 = "#3B2762"

    # Identidad principal
    BRAND = PURPLE_600
    BRAND_HOVER = PURPLE_500
    BRAND_ACTIVE = PURPLE_700
    BRAND_SOFT = PURPLE_100
    BRAND_SUBTLE = PURPLE_50

    # =========================================================
    # BACKGROUNDS
    # =========================================================

    BACKGROUND = "#F6F4F9"
    SURFACE = "#FFFFFF"
    SURFACE_SOFT = "#FBFAFD"
    SURFACE_TINTED = "#F8F5FC"

    # Superficies para efectos tipo glass
    GLASS = "#FFFFFF"
    GLASS_TINT = "#FCFAFF"

    # =========================================================
    # TEXT
    # =========================================================

    TEXT_PRIMARY = "#292532"
    TEXT_SECONDARY = "#6F6879"
    TEXT_MUTED = "#958E9F"
    TEXT_DISABLED = "#B5AFBC"
    TEXT_ON_BRAND = "#FFFFFF"

    # =========================================================
    # BORDERS
    # =========================================================

    BORDER = "#E8E2EE"
    BORDER_SOFT = "#EEEAF3"
    BORDER_STRONG = "#DCD3E7"
    BORDER_FOCUS = "#B99DDF"

    # =========================================================
    # STATES
    # =========================================================

    SUCCESS = "#42A879"
    SUCCESS_SOFT = "#EAF7F0"

    WARNING = "#D49A3A"
    WARNING_SOFT = "#FCF4E5"

    ERROR = "#D76570"
    ERROR_SOFT = "#FBECEF"

    INFO = "#6289C7"
    INFO_SOFT = "#EDF3FB"

    # =========================================================
    # INTERACTION
    # =========================================================

    HOVER = "#F4F0F9"
    HOVER_BRAND = "#EEE7F8"

    PRESSED = "#E9E1F4"

    SELECTED = "#EDE5FA"
    SELECTED_BORDER = "#D8C7EF"

    FOCUS_RING = "#CBB4E8"

    # =========================================================
    # SHADOWS
    # =========================================================

    SHADOW = "#30263D"

    # =========================================================
    # SPECIAL
    # =========================================================

    PURE_WHITE = "#FFFFFF"
    PURE_BLACK = "#000000"


__all__ = [
    "Colors",
]