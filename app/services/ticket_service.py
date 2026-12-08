from __future__ import annotations

from dataclasses import dataclass
from html import escape

from PySide6.QtCore import QSizeF
from PySide6.QtPrintSupport import QPrinter, QPrinterInfo
from PySide6.QtGui import QPageSize, QTextDocument

from app.database.database import get_connection
from app.services.config_service import get_setting, set_setting
from app.services.session_security import protected_operation
from PySide6.QtWidgets import QApplication


TICKET_WIDTHS_MM = {"58": 58.0, "80": 80.0}
SETTING_WIDTH = "ticket_width_mm"
SETTING_PRINTER = "ticket_printer_name"
SETTING_COPIES = "ticket_copies"
SETTING_FOOTER = "ticket_footer_text"

DEFAULT_FOOTER = (
    "GARANTÍA GENERAL DE REPARACIONES\n"
    "La garantía aplica únicamente sobre el servicio realizado por el taller y "
    "en los términos indicados al cliente al recibir su equipo. La garantía "
    "no cubre daños físicos, humedad, manipulación por terceros, golpes, "
    "accesorios o fallas distintas a la reparación realizada."
)


@dataclass
class TicketItem:
    name: str
    quantity: float
    unit_price: float
    line_total: float
    sku: str = ""


@dataclass
class TicketData:
    operation_id: int
    operation_number: str
    operation_type: str
    created_at: str
    closed_at: str
    client_name: str
    client_phone: str
    currency_code: str
    subtotal: float
    discount: float
    total: float
    payments: list[dict]
    items: list[TicketItem]
    service_order_folio: str = ""
    device_description: str = ""
    customer_provided_piece: bool = False
    labor_warranty_days: int = 0


def get_ticket_width() -> str:
    value = get_setting(SETTING_WIDTH, "58") or "58"
    return value if value in TICKET_WIDTHS_MM else "58"


def set_ticket_width(width: str) -> None:
    width = str(width).strip()
    if width not in TICKET_WIDTHS_MM:
        raise ValueError("El formato del ticket debe ser 58 mm u 80 mm.")
    set_setting(SETTING_WIDTH, width)


def get_ticket_printer_name() -> str:
    return get_setting(SETTING_PRINTER, "") or ""


def set_ticket_printer_name(name: str) -> None:
    set_setting(SETTING_PRINTER, (name or "").strip())


def get_ticket_copies() -> int:
    try:
        value = int(get_setting(SETTING_COPIES, "1") or 1)
    except ValueError:
        value = 1
    return max(1, min(value, 9))


def set_ticket_copies(copies: int) -> None:
    set_setting(SETTING_COPIES, str(max(1, min(int(copies), 9))))


def get_ticket_footer() -> str:
    return get_setting(SETTING_FOOTER, DEFAULT_FOOTER) or ""


def set_ticket_footer(text: str) -> None:
    set_setting(SETTING_FOOTER, text or "")


def list_printers() -> list[str]:
    """Devuelve los nombres de impresoras disponibles de forma compatible con PySide6."""
    printers = []
    for info in QPrinterInfo.availablePrinters():
        name = getattr(info, "printerName", None)
        if callable(name):
            name = name()
        if name:
            printers.append(str(name))
    return printers


def _money(value: float) -> float:
    return round(float(value or 0), 2)


def _format_qty(value: float) -> str:
    number = float(value or 0)
    return str(int(number)) if number.is_integer() else f"{number:.2f}".rstrip("0").rstrip(".")


def _format_amount(value: float) -> str:
    return chr(36) + "{:,.2f}".format(_money(value))


def get_ticket_data(operation_id: int, connection=None) -> TicketData:
    if operation_id is None:
        raise ValueError("La operación es obligatoria.")

    owns_connection = connection is None
    if owns_connection:
        connection = get_connection()

    try:
        row = connection.execute(
            """
            SELECT fo.id, fo.operation_number, fo.operation_type,
                   fo.created_at, fo.closed_at, fo.client_id,
                   fo.currency_code, fo.subtotal, fo.discount, fo.total,
                   c.name, c.phone, fo.service_order_id
            FROM financial_operations fo
            LEFT JOIN clients c ON c.id = fo.client_id
            WHERE fo.id = ? AND fo.status = 'CLOSED'
            """,
            (operation_id,),
        ).fetchone()

        if row is None:
            raise ValueError("La operación no existe o no está cerrada.")

        operation_type = (row[2] or "").upper()
        if operation_type not in {"VENTA", "REPARACION"}:
            raise ValueError("Esta operación no tiene ticket comercial.")

        payments = [
            {
                "method": payment[0] or "",
                "currency": payment[1] or "MXN",
                "received": float(payment[2] or 0),
                "applied": float(payment[3] or 0),
                "reference": payment[4] or "",
            }
            for payment in connection.execute(
                """
                SELECT payment_method, currency_code, received_amount,
                       applied_amount, reference
                FROM financial_payments
                WHERE financial_operation_id = ?
                ORDER BY id
                """,
                (operation_id,),
            ).fetchall()
        ]

        items: list[TicketItem] = []
        service_folio = ""
        device_description = ""
        customer_provided_piece = False
        labor_warranty_days = 0

        if operation_type == "VENTA":
            rows = connection.execute(
                """
                SELECT sku, product_name, quantity, unit_price, line_total
                FROM normal_sale_items
                WHERE financial_operation_id = ?
                ORDER BY id
                """,
                (operation_id,),
            ).fetchall()
            items = [
                TicketItem(
                    name=item[1] or "",
                    quantity=float(item[2] or 0),
                    unit_price=float(item[3] or 0),
                    line_total=float(item[4] or 0),
                    sku=item[0] or "",
                )
                for item in rows
            ]
        else:
            service_columns = {
                column[1]
                for column in connection.execute(
                    "PRAGMA table_info(service_orders)"
                ).fetchall()
            }
            extra_columns = []
            if "warranty_days" in service_columns:
                extra_columns.append("COALESCE(so.warranty_days, 0)")
            if "customer_provided_piece" in service_columns:
                extra_columns.append("COALESCE(so.customer_provided_piece, 0)")
            extra_sql = ", " + ", ".join(extra_columns) if extra_columns else ""
            service = connection.execute(
                """
                SELECT so.folio, d.brand, d.model{extra_sql}
                FROM service_orders so
                LEFT JOIN devices d ON d.id = so.device_id
                WHERE so.id = ?
                """.format(extra_sql=extra_sql),
                (row[12],),
            ).fetchone()
            if service:
                service_folio = service[0] or ""
                device_description = " ".join(
                    part for part in (service[1], service[2]) if part
                )
                extra_index = 3
                if "warranty_days" in service_columns:
                    labor_warranty_days = max(int(service[extra_index] or 0), 0)
                    extra_index += 1
                if "customer_provided_piece" in service_columns:
                    customer_provided_piece = bool(service[extra_index])
                # La garantía oficial, cuando existe, es la fuente principal.
                warranty_table = connection.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='service_order_warranties'"
                ).fetchone()
                if warranty_table:
                    warranty_columns = {
                        column[1]
                        for column in connection.execute(
                            "PRAGMA table_info(service_order_warranties)"
                        ).fetchall()
                    }
                    if (
                        "labor_warranty_days" in warranty_columns
                        and "warranty_days" in warranty_columns
                    ):
                        warranty_expression = (
                            "COALESCE(NULLIF(labor_warranty_days, 0), warranty_days, 0)"
                        )
                    elif "labor_warranty_days" in warranty_columns:
                        warranty_expression = "COALESCE(labor_warranty_days, 0)"
                    else:
                        warranty_expression = "COALESCE(warranty_days, 0)"
                    warranty_row = connection.execute(
                        "SELECT " + warranty_expression + " "
                        "FROM service_order_warranties "
                        "WHERE service_order_id = ? ORDER BY id DESC LIMIT 1",
                        (row[12],),
                    ).fetchone()
                    if warranty_row:
                        labor_warranty_days = max(int(warranty_row[0] or 0), 0)
            items = [
                TicketItem(
                    name="Reparación",
                    quantity=1,
                    unit_price=float(row[9] or 0),
                    line_total=float(row[9] or 0),
                )
            ]

        return TicketData(
            operation_id=int(row[0]),
            operation_number=row[1] or "",
            operation_type=operation_type,
            created_at=row[3] or "",
            closed_at=row[4] or "",
            client_name=row[10] or "",
            client_phone=row[11] or "",
            currency_code=row[6] or "MXN",
            subtotal=float(row[7] or 0),
            discount=float(row[8] or 0),
            total=float(row[9] or 0),
            payments=payments,
            items=items,
            service_order_folio=service_folio,
            device_description=device_description,
            customer_provided_piece=customer_provided_piece,
            labor_warranty_days=labor_warranty_days,
        )
    finally:
        if owns_connection:
            connection.close()


def render_ticket_html(
    ticket: TicketData,
    width_mm: float | None = None,
    footer_text: str | None = None,
) -> str:
    width_mm = width_mm or TICKET_WIDTHS_MM.get(get_ticket_width(), 58.0)
    business_name = get_setting("business_name", "eShokFix") or "eShokFix"
    address = get_setting("business_address", "") or ""
    phone = get_setting("business_phone", "") or ""
    whatsapp = get_setting("business_whatsapp", "") or ""
    footer = get_ticket_footer() if footer_text is None else (footer_text or "")

    title = "TICKET DE VENTA" if ticket.operation_type == "VENTA" else "TICKET DE REPARACIÓN"
    folio_label = ticket.service_order_folio or ticket.operation_number

    html = [
        f'<div style="font-family:Arial;width:{max(width_mm - 8, 40)}mm;color:#202027;">',
        '<div style="text-align:center;">',
        f'<div style="font-size:18pt;font-weight:bold;">{escape(business_name)}</div>',
        *(f'<div style="font-size:8.5pt;">{escape(value)}</div>' for value in (address, phone, whatsapp) if value),
        f'<div style="font-size:10pt;font-weight:bold;margin-top:5px;">{title}</div>',
        '</div><hr>',
        f'<div><b>Folio:</b> {escape(folio_label)}</div>',
        f'<div><b>Fecha:</b> {escape(ticket.closed_at or ticket.created_at)}</div>',
    ]

    if ticket.client_name:
        html.append(f'<div><b>Cliente:</b> {escape(ticket.client_name)}</div>')
    if ticket.client_phone:
        html.append(f'<div><b>Tel:</b> {escape(ticket.client_phone)}</div>')
    if ticket.device_description:
        html.append(f'<div><b>Equipo:</b> {escape(ticket.device_description)}</div>')
    if ticket.labor_warranty_days > 0:
        html.append(
            '<div style="margin-top:6px;padding:4px;border:1px solid #999;font-size:8.5pt;">'
            '<b>GARANTÍA DE MANO DE OBRA: '
            + str(ticket.labor_warranty_days)
            + ' días</b></div>'
        )
    if ticket.customer_provided_piece:
        html.append(
            '<div style="margin-top:6px;padding:4px;border:1px solid #555;font-size:8.5pt;">'
            '<b>PIEZA PROPORCIONADA POR EL CLIENTE</b><br>'
            'El cliente asume la responsabilidad por defectos de fábrica de esta pieza. '
            'La garantía del taller, si aplica, cubre únicamente la mano de obra.'
            '</div>'
        )

    html.append('<hr>')
    for item in ticket.items:
        html.extend([
            f'<div style="font-weight:bold;">{escape(item.name)}</div>',
            '<table width="100%" cellspacing="0" cellpadding="0"><tr>',
            f'<td>{_format_qty(item.quantity)} x {_format_amount(item.unit_price)}</td>',
            f'<td align="right">{_format_amount(item.line_total)}</td>',
            '</tr></table>',
        ])

    html.extend([
        '<hr>',
        f'<table width="100%" cellspacing="0" cellpadding="1"><tr><td>Subtotal</td><td align="right">{_format_amount(ticket.subtotal)}</td></tr>',
        f'<tr><td>Descuento</td><td align="right">-{_format_amount(ticket.discount)}</td></tr>',
        f'<tr><td style="font-size:12pt;font-weight:bold;">TOTAL</td><td align="right" style="font-size:12pt;font-weight:bold;">{_format_amount(ticket.total)} {escape(ticket.currency_code)}</td></tr></table>',
    ])

    if ticket.payments:
        html.append('<hr><div style="font-weight:bold;">Pagos</div>')
        for payment in ticket.payments:
            label = f"{payment['method']} · {payment['currency']}"
            html.append(
                f'<div>{escape(label)} <span style="float:right;">{_format_amount(payment["received"])}</span></div>'
            )
            if payment["reference"]:
                html.append(f'<div style="font-size:8pt;">Ref: {escape(payment["reference"])}</div>')

    if footer.strip():
        html.append(
            '<hr><div style="font-size:8pt;white-space:pre-wrap;">'
            + escape(footer)
            + '</div>'
        )

    html.append('</div>')
    return "".join(html)


def print_ticket_data(
    ticket: TicketData,
    *,
    printer_name: str | None = None,
    width: str | None = None,
    copies: int | None = None,
) -> None:
    printer_name = printer_name or get_ticket_printer_name()
    if not printer_name:
        raise ValueError("No hay una impresora configurada para tickets.")

    width_key = width or get_ticket_width()
    if width_key not in TICKET_WIDTHS_MM:
        raise ValueError("El formato del ticket debe ser 58 mm u 80 mm.")

    app = QApplication.instance()
    owner = getattr(app, "_main_window", None) if app is not None else None
    with protected_operation(owner, "Impresión de ticket"):
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPrinterName(printer_name)
        width_mm = TICKET_WIDTHS_MM[width_key]
        printer.setPageSize(QPageSize(QSizeF(width_mm, 200.0), QPageSize.Unit.Millimeter))
        printer.setPageMargins(2, 2, 2, 2, QPageSize.Unit.Millimeter)
    
        document = QTextDocument()
        document.setDocumentMargin(0)
        document.setHtml(render_ticket_html(ticket, width_mm))
    
        for _ in range(copies if copies is not None else get_ticket_copies()):
            document.print(printer)


def print_ticket(operation_id: int) -> None:
    print_ticket_data(get_ticket_data(operation_id))
