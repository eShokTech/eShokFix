"""Motor seguro de comandos para Emme.

La capa de lenguaje se mantiene separada de voz y UI. En esta primera etapa
solo expone consultas y navegación inocuas; no ejecuta SQL, shell ni mutaciones.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.services.permission_service import has_permission
from app.services.service_order_service import search_service_orders


READ_PERMISSIONS = (
    "services.create",
    "services.edit",
    "services.diagnosis.edit",
    "services.evidence.manage",
    "services.mark_ready",
    "services.status.change",
)

HELP_TEXT = (
    "Puedo ayudarte con consultas seguras. Prueba: "
    "'buscar expediente ORD-00001' o 'ayuda'. "
    "Las acciones que cambian datos requieren confirmación y permisos."
)


def _normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value or "")
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = re.sub(r"[¿?¡!.,;:]+", " ", value)
    return re.sub(r"\s+", " ", value).strip().lower()


def available_commands() -> tuple[str, ...]:
    """Lista de intenciones reconocidas, útil para UI, voz y pruebas."""
    return ("ayuda", "buscar expediente <folio o texto>")


def execute_command(text: str, user: dict[str, Any] | None) -> dict[str, Any]:
    """Interpreta una intención permitida y devuelve datos listos para presentar."""
    normalized = _normalize(text)
    if not normalized:
        return {"ok": False, "kind": "clarification", "message": "Dime qué necesitas consultar."}

    if normalized in {"ayuda", "ayudame", "que puedes hacer", "comandos"}:
        return {"ok": True, "kind": "help", "message": HELP_TEXT,
                "commands": list(available_commands())}

    match = re.fullmatch(r"(?:buscar|busca|encuentra) expediente (.+)", normalized)
    if match:
        if not user or not any(has_permission(user, key) for key in READ_PERMISSIONS):
            return {"ok": False, "kind": "forbidden",
                    "message": "Tu usuario no tiene permiso para consultar expedientes."}
        query = match.group(1).strip()
        if len(query) < 2:
            return {"ok": False, "kind": "clarification",
                    "message": "Indícame el folio o algún dato del expediente."}
        orders = search_service_orders(query)
        return {
            "ok": True,
            "kind": "service_order_search",
            "query": query,
            "count": len(orders),
            "items": [
                {
                    "id": int(order.id),
                    "folio": str(order.folio or ""),
                    "status": str(order.status or ""),
                    "client_name": str(order.customer_name or ""),
                    "technician": str(order.technician or ""),
                }
                for order in orders[:10]
            ],
        }

    return {"ok": False, "kind": "unsupported",
            "message": "Todavía no reconozco esa instrucción. Di 'ayuda' para ver lo disponible."}
