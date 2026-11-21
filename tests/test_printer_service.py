from __future__ import annotations

import os

import pytest

from app.services.printer_service import (
    PrinterBackendUnavailable,
    build_escpos_ticket,
    enumerate_printers,
    get_print_job,
    submit_ticket,
)


def test_escpos_ticket_contains_initialization_text_and_optional_cut():
    payload = build_escpos_ticket(
        ["eShokFix", "Prueba de impresión"],
        paper_width=58,
        cut=True,
    )

    assert payload.startswith(b"\x1b@")
    assert b"eShokFix" in payload
    assert payload.endswith(b"\x1dV\x00")


def test_escpos_ticket_wraps_lines_to_selected_paper_width():
    long_line = "A" * 60
    payload = build_escpos_ticket([long_line], paper_width=58, cut=False)

    text_payload = payload[len(b"\x1b@\x1ba\x00"):]
    assert b"\n" in text_payload
    assert not payload.endswith(b"\x1dV\x00")


@pytest.mark.parametrize("paper_width", [0, 57, 59, 80, 100])
def test_escpos_ticket_rejects_unsupported_widths(paper_width):
    if paper_width == 80:
        assert build_escpos_ticket(["ok"], paper_width=paper_width)
    else:
        with pytest.raises(ValueError):
            build_escpos_ticket(["ok"], paper_width=paper_width)


def test_enumerate_printers_reports_unavailable_off_windows():
    if os.name == "nt":
        pytest.skip("Este caso cubre el comportamiento fuera de Windows.")

    result = enumerate_printers()

    assert result["available"] is False
    assert result["printers"] == []
    assert "Windows" in result["reason"]


def test_submit_ticket_rejects_missing_printer_name():
    with pytest.raises(ValueError):
        submit_ticket("", ["Prueba"])


def test_get_print_job_rejects_invalid_id():
    with pytest.raises(ValueError):
        get_print_job("Impresora", 0)
