from __future__ import annotations

import sys
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QMessageBox, QVBoxLayout, QWidget


class EShokFixWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("eShokFix | Taller")
        self.resize(1440, 900)
        self.setMinimumSize(1100, 700)

        root = QWidget(self)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(36, 30, 36, 30)
        layout.setSpacing(16)

        title = QLabel("eShokFix")
        title.setObjectName("appTitle")
        subtitle = QLabel("Centro de operaciones del taller")
        subtitle.setObjectName("muted")
        status = QLabel("Escritorio inicializado. Los módulos y servicios se incorporarán por etapas.")
        status.setWordWrap(True)
        status.setObjectName("status")

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addStretch(1)
        layout.addWidget(status)
        layout.addStretch(2)
        self.setCentralWidget(root)
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #F7F5FA; color: #282333; }
            QLabel#appTitle { color: #6C4AB6; font-size: 34px; font-weight: 800; }
            QLabel#muted { color: #82788E; font-size: 14px; }
            QLabel#status { background: white; border: 1px solid #E8E1F0; border-radius: 12px; padding: 18px; font-size: 14px; }
        """)


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("eShokFix")
    app.setOrganizationName("eShokTech")
    app.setFont(QFont("Segoe UI", 10))
    window = EShokFixWindow()
    window.show()
    return app.exec()
