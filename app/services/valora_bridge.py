from pathlib import Path
import importlib.abc
import importlib.util
import sys
import types

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QPushButton


class _ValoraLoader(importlib.abc.Loader):
    def __init__(self, fullname, path):
        self.fullname = fullname
        self.path = Path(path)

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        source = self.path.read_text(encoding="utf-8")
        source = source.replace("from app.core.", "from app.valora.core.")
        source = source.replace("from app.data.", "from app.valora.data.")
        source = source.replace("from app.ui.", "from app.valora.ui.")
        module.__file__ = str(self.path)
        module.__package__ = self.fullname.rpartition(".")[0]
        if self.path.name == "__init__.py":
            module.__path__ = [str(self.path.parent)]
        exec(compile(source, str(self.path), "exec"), module.__dict__)


class _ValoraFinder(importlib.abc.MetaPathFinder):
    PREFIX = "app.valora."

    def __init__(self, root):
        self.root = Path(root)

    def find_spec(self, fullname, path=None, target=None):
        if fullname == "app.valora":
            init = self.root / "__init__.py"
            if init.exists():
                return importlib.util.spec_from_file_location(
                    fullname,
                    init,
                    loader=_ValoraLoader(fullname, init),
                    submodule_search_locations=[str(self.root)],
                )
            spec = importlib.util.spec_from_loader(fullname, loader=None)
            spec.submodule_search_locations = [str(self.root)]
            return spec

        if not fullname.startswith(self.PREFIX):
            return None

        relative = fullname[len(self.PREFIX):].replace(".", "/")
        package_init = self.root / relative / "__init__.py"
        if package_init.exists():
            return importlib.util.spec_from_file_location(
                fullname,
                package_init,
                loader=_ValoraLoader(fullname, package_init),
                submodule_search_locations=[str(package_init.parent)],
            )

        module_path = self.root / (relative + ".py")
        if module_path.exists():
            return importlib.util.spec_from_file_location(
                fullname,
                module_path,
                loader=_ValoraLoader(fullname, module_path),
            )
        return None


class ValoraWorkspace:
    """Carga eShok Valora como workspace embebido, sin ventana externa."""

    _module = None
    _finder = None

    @classmethod
    def _load_module(cls):
        if cls._module is not None:
            return cls._module

        valora_app = Path(r"C:\eShokValora\app")
        if not valora_app.exists():
            raise FileNotFoundError(
                "No se encontró eShokValora en C:\\eShokValora."
            )

        cls._finder = _ValoraFinder(valora_app)
        sys.meta_path.insert(0, cls._finder)

        module_name = "app.valora.main"
        module = importlib.import_module(module_name)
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

        return EmbeddedValora(parent)
