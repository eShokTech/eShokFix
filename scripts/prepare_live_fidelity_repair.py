"""Prepara un expediente LISTO para validar Fidelidad en el POS de reparación.

Uso desde la raíz del repositorio:
    python scripts/prepare_live_fidelity_repair.py
    python scripts/prepare_live_fidelity_repair.py --restore

El script no cierra ni cobra la reparación. Solo prepara datos de demostración.
"""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

from app.database.database import get_connection
from app.models.client import Client
from app.models.device import Device
from app.models.service_order import ServiceOrder
from app.services.client_service import create_client
from app.services.device_service import create_device
from app.services.service_order_service import (
    ACTION_MARK_READY,
    ACTION_START_DIAGNOSIS,
    ACTION_START_REPAIR,
    apply_service_order_action,
    create_service_order,
)
from app.services.config_service import get_setting, set_setting, delete_setting
from app.services.commercial_rules_service import calculate_fidelity_benefit

BACKUP = Path(".fidelity_live_settings_backup.json")
MISSING = "__ESHOK_MISSING_SETTING__"
DEMO_CLIENT = "PRUEBA FIDELIDAD EN VIVO"
DEMO_SERIAL = "ESHOK-FIDELIDAD-LIVE-001"
DEMO_FAILURE = "PRUEBA EN VIVO FIDELIDAD - CAMBIO DE PANTALLA"

DEMO_SETTINGS = {
    "commercial.fidelity.enabled": "1",
    "commercial.fidelity.benefit_type": "PERCENTAGE",
    "commercial.fidelity.benefit_value": "10",
    "commercial.fidelity.min_purchase_amount": "0",
    "commercial.fidelity.min_completed_operations": "0",
    "commercial.fidelity.min_total_spend": "0",
    "commercial.fidelity.max_uses_per_client": "0",
    "commercial.fidelity.min_purchase_enabled": "0",
    "commercial.fidelity.min_operations_enabled": "0",
    "commercial.fidelity.min_total_spend_enabled": "0",
    "commercial.fidelity.max_uses_enabled": "0",
}


def restore_settings() -> None:
    if not BACKUP.exists():
        print("No existe respaldo de configuración. No se cambió nada.")
        return
    previous = json.loads(BACKUP.read_text(encoding="utf-8"))
    for key, value in previous.items():
        if value == MISSING:
            delete_setting(key)
        else:
            set_setting(key, value)
    BACKUP.unlink()
    print("Configuración anterior de Fidelidad restaurada.")


def configure_demo_fidelity() -> None:
    if not BACKUP.exists():
        previous = {
            key: get_setting(key, MISSING)
            for key in DEMO_SETTINGS
        }
        BACKUP.write_text(
            json.dumps(previous, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    for key, value in DEMO_SETTINGS.items():
        set_setting(key, value)


def find_or_create_client() -> int:
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT id FROM clients WHERE name = ? ORDER BY id DESC LIMIT 1",
            (DEMO_CLIENT,),
        ).fetchone()
    finally:
        connection.close()
    if row:
        return int(row[0])
    return create_client(
        Client(
            name=DEMO_CLIENT,
            phone="8990000000",
            whatsapp="8990000000",
            email="",
            notes="Registro de demostración para validar Fidelidad en vivo. No es cliente real.",
        )
    )


def find_or_create_device(client_id: int) -> int:
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT id FROM devices WHERE client_id = ? AND serial_number = ? "
            "ORDER BY id DESC LIMIT 1",
            (client_id, DEMO_SERIAL),
        ).fetchone()
    finally:
        connection.close()
    if row:
        return int(row[0])
    return create_device(
        Device(
            client_id=client_id,
            brand="Apple",
            model="iPhone 13 (PRUEBA)",
            serial_number=DEMO_SERIAL,
            color="Negro",
            notes="Equipo ficticio de demostración para validar Fidelidad.",
        )
    )


def find_ready_order(client_id: int) -> tuple[int, str] | None:
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT id, folio FROM service_orders "
            "WHERE client_id = ? AND failure_description = ? AND status = 'LISTO' "
            "ORDER BY id DESC LIMIT 1",
            (client_id, DEMO_FAILURE),
        ).fetchone()
        return (int(row[0]), str(row[1])) if row else None
    finally:
        connection.close()


def main() -> None:
    if "--restore" in sys.argv:
        restore_settings()
        return

    configure_demo_fidelity()
    client_id = find_or_create_client()
    device_id = find_or_create_device(client_id)
    ready = find_ready_order(client_id)

    if ready:
        order_id, folio = ready
        print("Se reutilizó un expediente de demostración que ya estaba LISTO.")
    else:
        order = create_service_order(
            ServiceOrder(
                client_id=client_id,
                device_id=device_id,
                customer_name=DEMO_CLIENT,
                customer_phone="8990000000",
                failure_description=DEMO_FAILURE,
                diagnosis="Prueba controlada: pantalla dañada. Diagnóstico y reparación ficticios.",
                technician="Técnico de demostración",
                price=1000.00,
                advance=0.00,
                currency_code="MXN",
                payment_method="PENDIENTE",
                estimated_delivery_at=(datetime.now() + timedelta(days=1)).isoformat(timespec="minutes"),
                warranty_days=30,
                notes="EXPEDIENTE FICTICIO. No corresponde a un cliente ni equipo real.",
            )
        )
        apply_service_order_action(
            order.id, ACTION_START_DIAGNOSIS,
            notes="Prueba en vivo de Fidelidad: diagnóstico de demostración.",
        )
        apply_service_order_action(
            order.id, ACTION_START_REPAIR,
            notes="Prueba en vivo de Fidelidad: reparación ficticia.",
        )
        ready_order = apply_service_order_action(
            order.id, ACTION_MARK_READY,
            notes="Prueba en vivo de Fidelidad: expediente listo para entregar.",
        )
        order_id, folio = int(ready_order.id), ready_order.folio

    expected_discount = calculate_fidelity_benefit(1000.00)
    print()
    print("EXPEDIENTE DE PRUEBA PREPARADO")
    print(f"Folio: {folio}")
    print(f"ID interno: {order_id}")
    print(f"Cliente: {DEMO_CLIENT} (ficticio)")
    print("Equipo: Apple iPhone 13 (PRUEBA)")
    print("Estado: LISTO")
    print("Precio: $1,000.00 MXN")
    print(f"Fidelidad configurada: 10% = ${expected_discount:,.2f} MXN")
    print()
    print("Siguiente paso:")
    print("1. Abre eShokFix y entra a Servicios.")
    print(f"2. Busca el folio {folio} y pulsa Entregar/Cobrar.")
    print("3. En el POS debe aparecer el beneficio de Fidelidad.")
    print("4. Acepta el beneficio y verifica que el total baje a $900.00 MXN.")
    print("5. Para probar sin cerrar la operación, cancela el POS con su botón de cancelar.")
    print()
    print("Cuando termines la prueba, restaura los ajustes previos con:")
    print("    python scripts/prepare_live_fidelity_repair.py --restore")
    print("El expediente ficticio y el cliente de prueba se conservan para inspección;")
    print("el script no crea un cobro ni registra un uso de Fidelidad.")


if __name__ == "__main__":
    main()
