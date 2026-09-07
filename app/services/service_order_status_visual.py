from app.services.service_order_service import (
    STATUS_REGISTRADO,
    STATUS_DIAGNOSTICO,
    STATUS_ESPERANDO_AUTORIZACION,
    STATUS_EN_REPARACION,
    STATUS_LISTO,
    STATUS_ENTREGADO,
    STATUS_CANCELADO,
)


STATUS_VISUALS = {
    STATUS_REGISTRADO: {
        "label": "REGISTRADO",
        "color": "#2E9B5B",
        "icon": "check-circle",
        "animation": "pulse",
    },
    STATUS_DIAGNOSTICO: {
        "label": "DIAGNÓSTICO",
        "color": "#6C63FF",
        "icon": "search",
        "animation": "scan",
    },
    STATUS_ESPERANDO_AUTORIZACION: {
        "label": "ESPERANDO AUTORIZACIÓN",
        "color": "#D89B00",
        "icon": "clock",
        "animation": "pulse",
    },
    STATUS_EN_REPARACION: {
        "label": "EN REPARACIÓN",
        "color": "#6C63FF",
        "icon": "technician",
        "animation": "work",
    },
    STATUS_LISTO: {
        "label": "LISTO",
        "color": "#2E9B5B",
        "icon": "check",
        "animation": "ready",
    },
    STATUS_ENTREGADO: {
        "label": "ENTREGADO",
        "color": "#8E6CCF",
        "icon": "package-check",
        "animation": "none",
    },
    STATUS_CANCELADO: {
        "label": "CANCELADO",
        "color": "#C94A4A",
        "icon": "x-circle",
        "animation": "none",
    },
}


def get_status_visual(status):
    return STATUS_VISUALS.get(
        status,
        STATUS_VISUALS[STATUS_REGISTRADO],
    )