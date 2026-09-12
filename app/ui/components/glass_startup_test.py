import sys

from PySide6.QtWidgets import QApplication

from app.ui.components.glass_startup import GlassStartup


def main():
    app = QApplication(sys.argv)

    startup = GlassStartup()

    startup.show()
    startup.start()

    sys.exit(
        app.exec()
    )


if __name__ == "__main__":
    main()