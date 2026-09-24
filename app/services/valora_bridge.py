from pathlib import Path
import importlib.util
import sys
import types

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QPushButton


class ValoraWorkspace:
    """Cargador embebido de eShok Valora dentro de eShokFix."""

    _module = None

    @classmethod
    def _load_module(cls):
        if cls._module is not None:
            return cls._module

        valora_app = Path(r"C:\eShokValora\app")
        if not valora_app.exists():
            raise FileNotFoundError(
                "No se encontró eShokValora en C:\\eShokValora."
            )

        package_name = "app.valora"
        package = types.ModuleType(package_name)
        package.__path__ = [str(valora_app)]
        package.__package__ = package_name
        sys.modules[package_name] = package

        main_path = valora_app / "main.py"
        source = main_path.read_text(encoding="utf-8")
        source = source.replace("from app.core.", "from app.valora.core.")
        source = source.replace("from app.data.", "from app.valora.data.")
        source = source.replace("from app.ui.", "from app.valora.ui.")

        module_name = "app.valora.main"
        module = types.ModuleType(module_name)
        module.__file__ = str(main_path)
        module.__package__ = package_name
        module.__path__ = [str(valora_app)]
        sys.modules[module_name] = module
        exec(compile(source, str(main_path), "exec"), module.__dict__)
        cls._module = module
        return module

    def __new__(cls, parent=None):
        module = cls._load_module()
        base = module.ValoraWindow

        class EmbeddedValora(base):
            exit_requested = Signal()

            def __init__(self, parent=None):
                super().__init__()
                self.setParent(parent)
                self.setWindowFlags(Qt.WindowType.Widget)
                self.setMinimumSize(0, 0)
                self.setSizePolicy(
                    self.sizePolicy().horizontalPolicy(),
                    self.sizePolicy().verticalPolicy(),
                )

                central = self.centralWidget()
                if central is not None and central.layout() is not None:
                    header = central.layout().itemAt(0).widget()
                    if header is not None and header.layout() is not None:
                        button = QPushButton("← eShokFix")
                        button.setCursor(Qt.CursorShape.PointingHandCursor)
                        button.setMinimumHeight(34)
                        button.setStyleSheet(
                            "QPushButton {"
                            "background: transparent;"
                            "color: #617168;"
                            "border: 1px solid transparent;"
                            "border-radius: 17px;"
                            "padding: 0 12px;"
                            "font-size: 11px;"
                            "font-weight: 600;"
                            "}"
                            "QPushButton:hover {"
                            "background: #FFFFFF;"
                            "color: #177A55;"
                            "border: 1px solid #C6DED2;"
                            "}"
                        )
                        button.clicked.connect(self.exit_requested.emit)
                        header.layout().insertWidget(0, button)
                        self._fix_back_button = button

        instance = EmbeddedValora(parent)
        return instance
