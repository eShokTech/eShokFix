"""Catálogo central de categorías para evidencias de expedientes.

Las claves se mantienen estables para que otras partes del sistema puedan
reutilizarlas posteriormente, por ejemplo Timeline, documentos y reportes.
"""

EVIDENCE_TYPES = (
    ("RECEPCIÓN", "Evidencia tomada al recibir el equipo."),
    ("DAÑO INICIAL", "Daños o condiciones visibles al momento de recepción."),
    ("DIAGNÓSTICO", "Evidencia relacionada con pruebas y diagnóstico."),
    ("PROCESO", "Evidencia tomada durante la reparación."),
    ("REPARACIÓN TERMINADA", "Estado del equipo después de la reparación."),
    ("ENTREGA", "Evidencia correspondiente a la entrega del equipo."),
    ("OTRO", "Evidencia que no encaja en las categorías anteriores."),
)


EVIDENCE_TYPE_VALUES = tuple(
    value
    for value, _description in EVIDENCE_TYPES
)


def is_valid_evidence_type(value: str) -> bool:
    """Indica si una categoría pertenece al catálogo controlado."""
    return str(value or "").strip().upper() in EVIDENCE_TYPE_VALUES


def normalize_evidence_type(value: str) -> str:
    """Normaliza una categoría sin destruir valores históricos desconocidos."""
    cleaned = str(value or "").strip()

    if not cleaned:
        return "OTRO"

    upper = cleaned.upper()

    if upper in EVIDENCE_TYPE_VALUES:
        return upper

    # Los registros históricos pueden contener valores libres como
    # "Fotografía". Se conservan para no alterar datos existentes.
    return cleaned
