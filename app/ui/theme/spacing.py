"""
eShokFix Design System
Spacing Tokens

UI/UX-01
"""


class Spacing:
    """
    Escala de espaciado base de eShokFix.

    Mantener una escala común evita que cada View
    termine usando márgenes arbitrarios.
    """

    XXS = 2
    XS = 4
    SM = 6
    MD = 8
    LG = 12
    XL = 16
    XXL = 20
    XXXL = 24
    HUGE = 32
    GIANT = 40

    # Radios
    RADIUS_SM = 8
    RADIUS_MD = 12
    RADIUS_LG = 16
    RADIUS_XL = 20
    RADIUS_XXL = 24
    RADIUS_PILL = 999

    # Alturas de controles
    CONTROL_SM = 32
    CONTROL_MD = 36
    CONTROL_LG = 42
    CONTROL_XL = 48


__all__ = [
    "Spacing",
]