from dataclasses import dataclass

from PySide6.QtGui import QGuiApplication


@dataclass(frozen=True)
class ScreenInfo:
    """
    Información del área disponible del monitor donde se ejecuta eShokFix.
    """

    width: int
    height: int
    available_width: int
    available_height: int
    device_pixel_ratio: float
    logical_dpi: float


class UIAdaptationService:
    """
    Sistema central de adaptación de interfaz de eShokFix.

    Su objetivo es que los Views no dependan de una resolución fija
    y puedan consultar las dimensiones reales disponibles del monitor.

    La detección automática es el comportamiento predeterminado.
    """

    @staticmethod
    def get_screen(screen=None):
        """
        Devuelve la pantalla indicada o la pantalla primaria.
        """

        if screen is not None:
            return screen

        app = QGuiApplication.instance()

        if app is None:
            return None

        return app.primaryScreen()

    @classmethod
    def get_screen_info(cls, screen=None) -> ScreenInfo:
        """
        Obtiene información del área disponible del monitor.
        """

        screen = cls.get_screen(screen)

        if screen is None:
            return ScreenInfo(
                width=1200,
                height=750,
                available_width=1200,
                available_height=750,
                device_pixel_ratio=1.0,
                logical_dpi=96.0,
            )

        geometry = screen.geometry()
        available_geometry = screen.availableGeometry()

        return ScreenInfo(
            width=geometry.width(),
            height=geometry.height(),
            available_width=available_geometry.width(),
            available_height=available_geometry.height(),
            device_pixel_ratio=screen.devicePixelRatio(),
            logical_dpi=screen.logicalDotsPerInch(),
        )

    @classmethod
    def get_available_size(cls, screen=None):
        """
        Devuelve el tamaño realmente disponible para la ventana.
        """

        info = cls.get_screen_info(screen)

        return info.available_width, info.available_height

    @classmethod
    def get_initial_window_size(cls, screen=None):
        """
        Calcula un tamaño inicial razonable para la ventana.

        Nunca fuerza una resolución fija.
        Se basa en el espacio disponible del monitor.
        """

        width, height = cls.get_available_size(screen)

        # Dejamos un pequeño margen para que la ventana no nazca
        # pegada completamente a los bordes del escritorio.
        margin_width = 40
        margin_height = 40

        target_width = max(900, width - margin_width)
        target_height = max(600, height - margin_height)

        return target_width, target_height

    @classmethod
    def is_compact_height(cls, screen=None) -> bool:
        """
        Indica si el monitor tiene poco espacio vertical disponible.

        No cambia la interfaz por sí solo.
        Los Views pueden utilizar esta información cuando necesiten
        entrar en modo compacto.
        """

        _, height = cls.get_available_size(screen)

        return height < 800

    @classmethod
    def is_compact_width(cls, screen=None) -> bool:
        """
        Indica si el monitor tiene poco espacio horizontal disponible.
        """

        width, _ = cls.get_available_size(screen)

        return width < 1100

    @classmethod
    def get_ui_scale(cls, screen=None) -> float:
        """
        Obtiene un factor de escala lógico para la interfaz.

        Se basa principalmente en el DPI lógico de Qt.
        """

        info = cls.get_screen_info(screen)

        if info.logical_dpi <= 0:
            return 1.0

        return info.logical_dpi / 96.0

    @classmethod
    def get_profile(cls, screen=None):
        """
        Devuelve un perfil general de adaptación.

        Este perfil será utilizado progresivamente por los Views.
        """

        info = cls.get_screen_info(screen)

        if info.available_height < 720:
            density = "compact"
        elif info.available_height < 850:
            density = "normal"
        else:
            density = "comfortable"

        return {
            "screen_width": info.width,
            "screen_height": info.height,
            "available_width": info.available_width,
            "available_height": info.available_height,
            "device_pixel_ratio": info.device_pixel_ratio,
            "logical_dpi": info.logical_dpi,
            "ui_scale": cls.get_ui_scale(screen),
            "compact_width": info.available_width < 1100,
            "compact_height": info.available_height < 800,
            "density": density,
        }