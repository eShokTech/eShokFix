import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QVBoxLayout,
    QWidget,
)

from app.ui.components.glass_table import GlassTable


def main():
    app = QApplication(sys.argv)

    window = QMainWindow()
    window.setWindowTitle("eShokFix - Glass Table Test")
    window.resize(900, 560)

    central = QWidget()
    window.setCentralWidget(central)

    layout = QVBoxLayout(central)
    layout.setContentsMargins(30, 30, 30, 30)

    table = GlassTable()

    table.setColumnCount(4)
    table.setHorizontalHeaderLabels(
        [
            "SERVICIO",
            "CLIENTE",
            "EQUIPO",
            "ESTADO",
        ]
    )

    rows = [
        (
            "Cambio de pantalla",
            "Juan Pérez",
            "iPhone 13",
            "EN PROCESO",
        ),
        (
            "Mantenimiento",
            "María López",
            "Lenovo IdeaPad",
            "RECIBIDO",
        ),
        (
            "Cambio de batería",
            "Carlos García",
            "Samsung A54",
            "ENTREGADO",
        ),
        (
            "Centro de carga",
            "Ana Torres",
            "Xiaomi Redmi Note 12",
            "EN PROCESO",
        ),
        (
            "Formateo",
            "Luis Martínez",
            "HP Pavilion",
            "RECIBIDO",
        ),
        (
            "Cambio de pantalla",
            "Sofía Ramírez",
            "iPhone 11",
            "ENTREGADO",
        ),
    ]

    table.setRowCount(len(rows))

    for row_index, row_data in enumerate(rows):

        for column_index, value in enumerate(row_data):

            item = table.item(
                row_index,
                column_index,
            )

            if item is None:
                item = table.item(
                    row_index,
                    column_index,
                )

            from PySide6.QtWidgets import QTableWidgetItem

            item = QTableWidgetItem(value)

            item.setTextAlignment(
                Qt.AlignmentFlag.AlignLeft
                | Qt.AlignmentFlag.AlignVCenter
            )

            table.setItem(
                row_index,
                column_index,
                item,
            )

    table.setColumnWidth(0, 220)
    table.setColumnWidth(1, 170)
    table.setColumnWidth(2, 190)

    layout.addWidget(table)

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()