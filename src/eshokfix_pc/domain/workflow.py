from __future__ import annotations

STATUSES = (
    "REGISTRADO", "DIAGNOSTICO", "ESPERANDO_AUTORIZACION", "EN_REPARACION",
    "LISTO", "NO_REPARABLE", "ENTREGADO", "CANCELADO",
)
ALIASES = {
    "RECIBIDO": "REGISTRADO",
    "ESPERA_AUTORIZACION": "ESPERANDO_AUTORIZACION",
    "REPARACION": "EN_REPARACION",
    "ESPERA_REFACCION": "EN_REPARACION",
    "PRUEBAS": "EN_REPARACION",
}
LABELS = {
    "REGISTRADO": "Registrado",
    "DIAGNOSTICO": "Diagnóstico",
    "ESPERANDO_AUTORIZACION": "Esperando autorización",
    "EN_REPARACION": "En reparación",
    "LISTO": "Listo",
    "NO_REPARABLE": "No reparable",
    "ENTREGADO": "Entregado",
    "CANCELADO": "Cancelado",
}
TRANSITIONS = {
    "REGISTRADO": {"DIAGNOSTICO", "EN_REPARACION", "CANCELADO"},
    "DIAGNOSTICO": {"ESPERANDO_AUTORIZACION", "EN_REPARACION", "NO_REPARABLE", "CANCELADO"},
    "ESPERANDO_AUTORIZACION": {"EN_REPARACION", "CANCELADO"},
    "EN_REPARACION": {"LISTO", "CANCELADO"},
    "LISTO": {"EN_REPARACION", "ENTREGADO"},
    "NO_REPARABLE": {"ENTREGADO"},
    "ENTREGADO": set(),
    "CANCELADO": set(),
}


def normalize(status: str) -> str:
    value = str(status or "").strip().upper()
    return ALIASES.get(value, value or "REGISTRADO")


def can_transition(current: str, target: str) -> bool:
    old, new = normalize(current), normalize(target)
    return old == new or new in TRANSITIONS.get(old, set())


def label(status: str) -> str:
    value = normalize(status)
    return LABELS.get(value, value)
