from __future__ import annotations

STATUSES = (
    "RECIBIDO", "DIAGNOSTICO", "ESPERA_AUTORIZACION", "ESPERA_REFACCION",
    "REPARACION", "PRUEBAS", "LISTO", "ENTREGADO", "CANCELADO",
)
LABELS = {
    "RECIBIDO": "Recibido",
    "DIAGNOSTICO": "Diagnóstico",
    "ESPERA_AUTORIZACION": "Esperando autorización",
    "ESPERA_REFACCION": "Esperando refacción",
    "REPARACION": "En reparación",
    "PRUEBAS": "Pruebas",
    "LISTO": "Listo para entregar",
    "ENTREGADO": "Entregado",
    "CANCELADO": "Cancelado",
}
TRANSITIONS = {
    "RECIBIDO": {"DIAGNOSTICO", "CANCELADO"},
    "DIAGNOSTICO": {"ESPERA_AUTORIZACION", "ESPERA_REFACCION", "REPARACION", "CANCELADO"},
    "ESPERA_AUTORIZACION": {"ESPERA_REFACCION", "REPARACION", "CANCELADO"},
    "ESPERA_REFACCION": {"REPARACION", "CANCELADO"},
    "REPARACION": {"PRUEBAS", "ESPERA_REFACCION", "ESPERA_AUTORIZACION", "CANCELADO"},
    "PRUEBAS": {"REPARACION", "LISTO"},
    "LISTO": {"ENTREGADO", "REPARACION"},
    "ENTREGADO": set(),
    "CANCELADO": set(),
}


def can_transition(current: str, target: str) -> bool:
    return current == target or target in TRANSITIONS.get(current, set())


def label(status: str) -> str:
    return LABELS.get(status, status)
