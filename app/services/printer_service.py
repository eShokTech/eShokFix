"""Windows print-spooler integration for local eShokFix mobile printing.

The API sends ESC/POS RAW jobs through the Windows spooler. The USB device
continues to use its installed Windows printer driver/port configuration.
"""
from __future__ import annotations

import os
import textwrap
from typing import Any


class PrinterBackendUnavailable(RuntimeError):
    """The Windows print-spooler backend cannot be used on this PC."""


def _load_win32print():
    if os.name != "nt":
        raise PrinterBackendUnavailable(
            "La impresión USB desde el PC requiere Windows y su servicio de impresión."
        )
    try:
        import win32print  # type: ignore[import-not-found]
    except ImportError as exc:
        raise PrinterBackendUnavailable(
            "Falta pywin32. Instala las dependencias de eShokFix en Windows."
        ) from exc
    return win32print


def enumerate_printers() -> dict[str, Any]:
    """List local and connected Windows printers without exposing raw ports."""
    try:
        win32print = _load_win32print()
    except PrinterBackendUnavailable as exc:
        return {"available": False, "default_printer": None, "printers": [], "reason": str(exc)}

    flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
    entries = win32print.EnumPrinters(flags, None, 2) or []
    try:
        default_printer = win32print.GetDefaultPrinter()
    except Exception:
        default_printer = None

    printers = []
    for item in entries:
        name = str(item.get("pPrinterName") or "").strip()
        if not name:
            continue
        printers.append({
            "name": name,
            "port": str(item.get("pPortName") or ""),
            "driver": str(item.get("pDriverName") or ""),
            "status": int(item.get("Status") or 0),
            "jobs": int(item.get("cJobs") or 0),
            "is_default": name == default_printer,
        })
    printers.sort(key=lambda item: (not item["is_default"], item["name"].casefold()))
    return {
        "available": True,
        "default_printer": default_printer,
        "printers": printers,
        "reason": None,
    }


def build_escpos_ticket(
    lines: list[str],
    *,
    paper_width: int = 80,
    cut: bool = True,
) -> bytes:
    """Build a plain text ESC/POS ticket; no client-provided raw commands."""
    if paper_width not in (58, 80):
        raise ValueError("El ancho de papel debe ser 58 u 80 mm.")
    if not isinstance(lines, list) or not lines or len(lines) > 100:
        raise ValueError("El ticket debe incluir entre 1 y 100 líneas.")
    width = 32 if paper_width == 58 else 48
    payload = bytearray(b"\x1b@")
    payload.extend(b"\x1ba\x00")
    for raw_line in lines:
        if not isinstance(raw_line, str):
            raise ValueError("Todas las líneas del ticket deben ser texto.")
        line = "".join(
            character for character in raw_line
            if character >= " " and character != "\x7f"
        )
        wrapped = textwrap.wrap(
            line,
            width=width,
            break_long_words=True,
            break_on_hyphens=False,
            replace_whitespace=False,
            drop_whitespace=True,
        ) or [""]
        for part in wrapped:
            payload.extend(part.encode("cp850", errors="replace"))
            payload.extend(b"\n")
    payload.extend(b"\n\n")
    if cut:
        payload.extend(b"\x1dV\x00")
    return bytes(payload)


def submit_ticket(
    printer_name: str,
    lines: list[str],
    *,
    paper_width: int = 80,
    cut: bool = True,
    document_name: str = "eShokFix",
) -> dict[str, Any]:
    """Submit a RAW ESC/POS ticket to the selected installed Windows printer."""
    name = (printer_name or "").strip()
    if not name:
        raise ValueError("Selecciona una impresora.")
    if len(name) > 256:
        raise ValueError("El nombre de la impresora es demasiado largo.")
    title = (document_name or "eShokFix").strip()[:128] or "eShokFix"
    data = build_escpos_ticket(lines, paper_width=paper_width, cut=cut)
    win32print = _load_win32print()

    handle = win32print.OpenPrinter(name)
    document_started = False
    page_started = False
    job_id = None
    bytes_written = 0
    try:
        info = win32print.GetPrinter(handle, 2)
        actual_name = str(info.get("pPrinterName") or name)
        job_id = win32print.StartDocPrinter(
            handle, 1, (title, None, "RAW")
        )
        document_started = True
        win32print.StartPagePrinter(handle)
        page_started = True
        bytes_written = int(win32print.WritePrinter(handle, data) or 0)
        win32print.EndPagePrinter(handle)
        page_started = False
        win32print.EndDocPrinter(handle)
        document_started = False
        return {
            "job_id": int(job_id),
            "printer_name": actual_name,
            "bytes_written": bytes_written,
            "status": "SUBMITTED",
        }
    finally:
        if page_started:
            try:
                win32print.EndPagePrinter(handle)
            except Exception:
                pass
        if document_started:
            try:
                win32print.EndDocPrinter(handle)
            except Exception:
                pass
        win32print.ClosePrinter(handle)


def get_print_job(printer_name: str, job_id: int) -> dict[str, Any]:
    """Read the Windows spooler state for a submitted job."""
    name = (printer_name or "").strip()
    if not name:
        raise ValueError("Selecciona una impresora.")
    if job_id <= 0:
        raise ValueError("El identificador del trabajo no es válido.")
    win32print = _load_win32print()
    handle = win32print.OpenPrinter(name)
    try:
        job = win32print.GetJob(handle, int(job_id), 1)
        return {
            "job_id": int(job_id),
            "printer_name": name,
            "status": int(job.get("Status") or 0),
            "status_text": str(job.get("pStatus") or ""),
            "document_name": str(job.get("pDocument") or ""),
            "submitted": True,
        }
    except Exception as exc:
        return {
            "job_id": int(job_id),
            "printer_name": name,
            "status": None,
            "status_text": "El trabajo ya no está en la cola o Windows no pudo consultarlo.",
            "document_name": "",
            "submitted": False,
            "detail": str(exc),
        }
    finally:
        win32print.ClosePrinter(handle)
