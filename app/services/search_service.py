"""
Motor de búsqueda inteligente de eShokFix.

B4.1.1: búsqueda local, rápida y determinista para clientes, equipos
Y expedientes. Este módulo no depende de ninguna vista de Qt.
"""

from dataclasses import dataclass, field
import re
import unicodedata

from app.database.database import get_connection


@dataclass
class SearchResult:
    """Resultado normalizado de una búsqueda."""

    result_type: str
    record_id: int
    title: str
    subtitle: str = ""
    score: float = 0.0
    metadata: dict = field(default_factory=dict)


RESULT_CLIENT = "client"
RESULT_DEVICE = "device"
RESULT_SERVICE_ORDER = "service_order"


_IDENTIFIER_PATTERNS = {
    RESULT_CLIENT: re.compile(r"^cl\s*-?\s*(\d+)$", re.IGNORECASE),
    RESULT_DEVICE: re.compile(r"^eq\s*-?\s*(\d+)$", re.IGNORECASE),
    RESULT_SERVICE_ORDER: re.compile(
        r"^(?:ord|orden)\s*-?\s*(\d+)$", re.IGNORECASE
    ),
}


def normalize_text(value: str | None) -> str:
    """Normaliza texto para comparación sin alterar el dato original."""
    if value is None:
        return ""
    value = str(value).strip().lower()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(c for c in value if not unicodedata.combining(c))
    value = re.sub(r"[-_/]+", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def normalize_compact(value: str | None) -> str:
    """Normaliza eliminando separadores para identificadores."""
    return re.sub(r"[^a-z0-9]", "", normalize_text(value))


def _normalize_phone(value: str | None) -> str:
    """Normaliza teléfonos dejando únicamente dígitos."""
    if value is None:
        return ""
    return re.sub(r"\D", "", str(value))


def _tokens(value: str | None) -> list[str]:
    normalized = normalize_text(value)
    return normalized.split() if normalized else []


def _field_score(query: str, value: str | None, weight: float) -> float:
    """Puntúa una coincidencia dentro de un campo individual."""
    if not value:
        return 0.0

    query_normalized = normalize_text(query)
    value_normalized = normalize_text(value)
    query_compact = normalize_compact(query)
    value_compact = normalize_compact(value)
    query_tokens = _tokens(query)

    if not query_normalized or not value_normalized:
        return 0.0

    if value_normalized == query_normalized:
        return weight

    if query_compact and value_compact == query_compact:
        return weight * 0.96

    if query_normalized in value_normalized:
        return weight * 0.76

    if query_tokens:
        matched = sum(
            1 for token in query_tokens if token in value_normalized
        )
        if matched == len(query_tokens):
            return weight * (0.68 + min(0.08, 0.02 * (matched - 1)))
        if matched:
            return weight * 0.34 * (matched / len(query_tokens))

    return 0.0


def _score_fields(
    query: str,
    fields: list[tuple[str | None, float]],
    *,
    phone_fields: set[int] | None = None,
) -> float:
    """Calcula una puntuación por campo y premia coincidencias múltiples."""
    if not normalize_text(query):
        return 0.0

    phone_fields = phone_fields or set()
    query_phone = _normalize_phone(query)
    scores: list[float] = []

    for index, (value, weight) in enumerate(fields):
        if index in phone_fields and query_phone:
            value_phone = _normalize_phone(value)
            if value_phone == query_phone:
                scores.append(weight)
            elif query_phone and query_phone in value_phone:
                scores.append(weight * 0.76)
            else:
                scores.append(0.0)
        else:
            scores.append(_field_score(query, value, weight))

    positive = sorted((score for score in scores if score > 0), reverse=True)
    if not positive:
        return 0.0

    total = positive[0]
    if len(positive) > 1:
        total += positive[1] * 0.32
    if len(positive) > 2:
        total += positive[2] * 0.14
    if len(positive) > 3:
        total += positive[3] * 0.06

    return total


def _score_related_tokens(query: str, groups: list[list[str | None]]) -> float:
    """Premia consultas cuyos tokens aparecen en campos relacionados."""
    tokens = _tokens(query)
    if len(tokens) < 2:
        return 0.0

    normalized_groups = [
        [normalize_text(value) for value in group if value]
        for group in groups
    ]
    matched_tokens = 0
    matched_groups: set[int] = set()

    for token in tokens:
        token_groups = [
            index
            for index, group in enumerate(normalized_groups)
            if any(token in value for value in group)
        ]
        if token_groups:
            matched_tokens += 1
            matched_groups.update(token_groups)

    if matched_tokens != len(tokens):
        return 0.0

    return 18.0 + min(12.0, max(0, len(matched_groups) - 1) * 4.0)


def _search_clients(connection, query: str) -> list[SearchResult]:
    rows = connection.execute(
        """
        SELECT id, name, phone, whatsapp, email, client_number, is_active
        FROM clients
        WHERE is_active = 1
        """
    ).fetchall()
    results = []

    for row in rows:
        client_id, name, phone, whatsapp, email, client_number, is_active = row
        fields = [
            (name, 100.0),
            (phone, 92.0),
            (whatsapp, 92.0),
            (email, 82.0),
            (f"CL{client_number}", 120.0),
        ]
        score = _score_fields(query, fields, phone_fields={1, 2})
        score += _score_related_tokens(query, [[name], [phone, whatsapp, email]])

        if score <= 0:
            continue

        results.append(SearchResult(
            result_type=RESULT_CLIENT,
            record_id=client_id,
            title=f"CL{client_number} · {name or 'Cliente sin nombre'}",
            subtitle=phone or whatsapp or email or "",
            score=score,
            metadata={
                "client_number": client_number,
                "name": name or "",
                "phone": phone or "",
                "whatsapp": whatsapp or "",
                "email": email or "",
                "is_active": bool(is_active),
            },
        ))

    return results


def _search_devices(connection, query: str) -> list[SearchResult]:
    rows = connection.execute(
        """
        SELECT d.id, d.client_id, d.brand, d.model, d.imei, d.imei2,
               d.serial_number, d.client_device_number, d.is_active,
               c.name, c.client_number
        FROM devices AS d
        LEFT JOIN clients AS c ON c.id = d.client_id
        WHERE d.is_active = 1
        """
    ).fetchall()
    results = []

    for row in rows:
        (
            device_id, client_id, brand, model, imei, imei2, serial_number,
            device_number, is_active, client_name, client_number,
        ) = row

        description = " ".join(
            value.strip() for value in (brand or "", model or "")
            if value and value.strip()
        ) or "Equipo sin descripción"
        code = f"EQ{device_number}" if device_number is not None else "EQ-"

        fields = [
            (description, 100.0), (brand, 82.0), (model, 96.0),
            (imei, 125.0), (imei2, 120.0), (serial_number, 115.0),
            (code, 120.0), (client_name, 60.0),
            (f"CL{client_number}" if client_number is not None else "", 60.0),
        ]
        score = _score_fields(query, fields, phone_fields=set())
        score += _score_related_tokens(
            query,
            [[brand, model], [imei, imei2, serial_number], [client_name], [code]],
        )

        if score <= 0:
            continue

        subtitle_parts = []
        if imei:
            subtitle_parts.append(f"IMEI: {imei}")
        if client_name:
            subtitle_parts.append(f"Cliente: {client_name}")

        results.append(SearchResult(
            result_type=RESULT_DEVICE,
            record_id=device_id,
            title=f"{code} · {description}",
            subtitle=" · ".join(subtitle_parts),
            score=score,
            metadata={
                "client_id": client_id,
                "client_number": client_number,
                "client_name": client_name or "",
                "brand": brand or "",
                "model": model or "",
                "imei": imei or "",
                "imei2": imei2 or "",
                "serial_number": serial_number or "",
                "client_device_number": device_number,
                "is_active": bool(is_active),
            },
        ))

    return results


def _search_service_orders(connection, query: str) -> list[SearchResult]:
    rows = connection.execute(
        """
        SELECT so.id, so.folio, so.client_id, so.device_id,
               so.failure_description, so.diagnosis, so.status,
               so.customer_name, so.customer_phone,
               c.name, c.client_number,
               d.brand, d.model, d.imei, d.imei2, d.serial_number,
               d.client_device_number
        FROM service_orders AS so
        LEFT JOIN clients AS c ON c.id = so.client_id
        LEFT JOIN devices AS d ON d.id = so.device_id
        """
    ).fetchall()
    results = []

    for row in rows:
        (
            order_id, folio, client_id, device_id, failure_description,
            diagnosis, status, customer_name, customer_phone,
            client_name, client_number, brand, model, imei, imei2,
            serial_number, device_number,
        ) = row

        actual_client_name = (client_name or customer_name or "").strip()
        device_description = " ".join(
            value.strip() for value in (brand or "", model or "")
            if value and value.strip()
        )

        fields = [
            (folio, 135.0), (actual_client_name, 95.0),
            (customer_phone, 90.0), (device_description, 100.0),
            (brand, 78.0), (model, 94.0), (imei, 120.0),
            (imei2, 115.0), (serial_number, 112.0),
            (failure_description, 88.0), (diagnosis, 75.0),
            (status, 55.0),
            (f"CL{client_number}" if client_number is not None else "", 105.0),
            (f"EQ{device_number}" if device_number is not None else "", 105.0),
        ]
        score = _score_fields(query, fields, phone_fields={2})
        score += _score_related_tokens(
            query,
            [
                [actual_client_name],
                [device_description, brand, model],
                [imei, imei2, serial_number],
                [failure_description, diagnosis],
                [folio],
            ],
        )

        if score <= 0:
            continue

        results.append(SearchResult(
            result_type=RESULT_SERVICE_ORDER,
            record_id=order_id,
            title=f"{folio or '-'} · {device_description or 'Equipo'}",
            subtitle=(
                f"Cliente: {actual_client_name or 'Cliente ocasional'}"
                f" · {failure_description or 'Sin descripción'}"
            ),
            score=score,
            metadata={
                "folio": folio or "",
                "client_id": client_id,
                "client_number": client_number,
                "client_name": actual_client_name,
                "device_id": device_id,
                "device_number": device_number,
                "device_description": device_description,
                "failure_description": failure_description or "",
                "diagnosis": diagnosis or "",
                "status": status or "",
            },
        ))

    return results


def _sort_results(results: list[SearchResult]) -> list[SearchResult]:
    type_priority = {RESULT_SERVICE_ORDER: 3, RESULT_DEVICE: 2, RESULT_CLIENT: 1}
    return sorted(
        results,
        key=lambda result: (
            -result.score,
            -type_priority.get(result.result_type, 0),
            result.title.lower(),
        ),
    )


def search(
    search_text: str,
    *,
    limit: int = 50,
    include_clients: bool = True,
    include_devices: bool = True,
    include_service_orders: bool = True,
) -> list[SearchResult]:
    """Ejecuta una búsqueda inteligente local, sin modificar datos."""
    query = normalize_text(search_text)
    if not query or limit <= 0:
        return []

    connection = get_connection()
    try:
        results: list[SearchResult] = []
        if include_clients:
            results.extend(_search_clients(connection, query))
        if include_devices:
            results.extend(_search_devices(connection, query))
        if include_service_orders:
            results.extend(_search_service_orders(connection, query))
        return _sort_results(results)[:limit]
    finally:
        connection.close()


def search_clients(search_text: str, *, limit: int = 50) -> list[SearchResult]:
    return search(search_text, limit=limit, include_clients=True,
                  include_devices=False, include_service_orders=False)


def search_devices(search_text: str, *, limit: int = 50) -> list[SearchResult]:
    return search(search_text, limit=limit, include_clients=False,
                  include_devices=True, include_service_orders=False)


def search_service_orders(search_text: str, *, limit: int = 50) -> list[SearchResult]:
    return search(search_text, limit=limit, include_clients=False,
                  include_devices=False, include_service_orders=True)


__all__ = [
    "SearchResult", "RESULT_CLIENT", "RESULT_DEVICE",
    "RESULT_SERVICE_ORDER", "normalize_text", "normalize_compact",
    "search", "search_clients", "search_devices", "search_service_orders",
]
