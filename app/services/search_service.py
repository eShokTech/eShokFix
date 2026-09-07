"""
Motor de búsqueda inteligente de eShokFix.

B4.1: búsqueda local, rápida y determinista para clientes, equipos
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
        r"^(?:ord|orden)\s*-?\s*(\d+)$",
        re.IGNORECASE,
    ),
}


def normalize_text(value: str | None) -> str:
    """Normaliza texto para comparación sin alterar el dato original."""

    if value is None:
        return ""

    value = str(value).strip().lower()
    value = unicodedata.normalize("NFKD", value)
    value = "".join(
        character
        for character in value
        if not unicodedata.combining(character)
    )

    value = re.sub(r"[-_/]+", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def normalize_compact(value: str | None) -> str:
    """Normaliza eliminando separadores para identificadores."""

    return re.sub(r"[^a-z0-9]", "", normalize_text(value))


def _tokens(value: str | None) -> list[str]:
    normalized = normalize_text(value)
    if not normalized:
        return []
    return normalized.split()


def _contains_all_tokens(query_tokens: list[str], fields: list[str]) -> bool:
    normalized_fields = [normalize_text(field) for field in fields if field]
    return all(
        any(token in field for field in normalized_fields)
        for token in query_tokens
    )


def _score_fields(
    query: str,
    fields: list[tuple[str, float]],
) -> float:
    """Calcula una puntuación sencilla y determinista por campos."""

    query_normalized = normalize_text(query)
    query_compact = normalize_compact(query)
    query_tokens = _tokens(query)

    if not query_normalized:
        return 0.0

    best = 0.0

    for value, exact_weight in fields:
        normalized = normalize_text(value)
        compact = normalize_compact(value)

        if not normalized:
            continue

        if normalized == query_normalized:
            best = max(best, exact_weight)
            continue

        if compact and compact == query_compact:
            best = max(best, exact_weight * 0.95)
            continue

        if query_normalized in normalized:
            best = max(best, exact_weight * 0.75)
            continue

        if query_tokens and _contains_all_tokens(query_tokens, [normalized]):
            best = max(best, exact_weight * 0.65)

    return best


def _identifier_number(query: str, result_type: str) -> int | None:
    match = _IDENTIFIER_PATTERNS[result_type].match(query.strip())
    if not match:
        return None
    return int(match.group(1))


def _search_clients(connection, query: str, query_tokens: list[str]) -> list[SearchResult]:
    rows = connection.execute(
        """
        SELECT
            id,
            name,
            phone,
            whatsapp,
            email,
            client_number,
            is_active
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

        score = _score_fields(query, fields)

        if query_tokens and _contains_all_tokens(
            query_tokens,
            [name, phone, whatsapp, email, f"CL{client_number}"],
        ):
            score = max(score, 88.0)

        if score <= 0:
            continue

        results.append(
            SearchResult(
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
            )
        )

    return results


def _search_devices(connection, query: str, query_tokens: list[str]) -> list[SearchResult]:
    rows = connection.execute(
        """
        SELECT
            d.id,
            d.client_id,
            d.brand,
            d.model,
            d.imei,
            d.imei2,
            d.serial_number,
            d.client_device_number,
            d.is_active,
            c.name,
            c.client_number
        FROM devices AS d
        LEFT JOIN clients AS c
            ON c.id = d.client_id
        WHERE d.is_active = 1
        """
    ).fetchall()

    results = []

    for row in rows:
        (
            device_id,
            client_id,
            brand,
            model,
            imei,
            imei2,
            serial_number,
            device_number,
            is_active,
            client_name,
            client_number,
        ) = row

        description = " ".join(
            value.strip()
            for value in [brand or "", model or ""]
            if value and value.strip()
        ) or "Equipo sin descripción"

        code = f"EQ{device_number}" if device_number is not None else "EQ-"

        fields = [
            (description, 100.0),
            (brand, 82.0),
            (model, 96.0),
            (imei, 125.0),
            (imei2, 120.0),
            (serial_number, 115.0),
            (code, 120.0),
            (client_name, 60.0),
            (f"CL{client_number}" if client_number is not None else "", 60.0),
        ]

        score = _score_fields(query, fields)

        all_fields = [
            description,
            brand,
            model,
            imei,
            imei2,
            serial_number,
            code,
            client_name,
            f"CL{client_number}" if client_number is not None else "",
        ]

        if query_tokens and _contains_all_tokens(query_tokens, all_fields):
            score = max(score, 84.0)

        if score <= 0:
            continue

        subtitle_parts = []
        if imei:
            subtitle_parts.append(f"IMEI: {imei}")
        if client_name:
            subtitle_parts.append(f"Cliente: {client_name}")

        results.append(
            SearchResult(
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
            )
        )

    return results


def _search_service_orders(
    connection,
    query: str,
    query_tokens: list[str],
) -> list[SearchResult]:
    rows = connection.execute(
        """
        SELECT
            so.id,
            so.folio,
            so.client_id,
            so.device_id,
            so.failure_description,
            so.diagnosis,
            so.status,
            so.customer_name,
            so.customer_phone,
            c.name,
            c.client_number,
            d.brand,
            d.model,
            d.imei,
            d.imei2,
            d.serial_number,
            d.client_device_number
        FROM service_orders AS so
        LEFT JOIN clients AS c
            ON c.id = so.client_id
        LEFT JOIN devices AS d
            ON d.id = so.device_id
        """
    ).fetchall()

    results = []

    for row in rows:
        (
            order_id,
            folio,
            client_id,
            device_id,
            failure_description,
            diagnosis,
            status,
            customer_name,
            customer_phone,
            client_name,
            client_number,
            brand,
            model,
            imei,
            imei2,
            serial_number,
            device_number,
        ) = row

        actual_client_name = (client_name or customer_name or "").strip()
        device_description = " ".join(
            value.strip()
            for value in [brand or "", model or ""]
            if value and value.strip()
        )

        fields = [
            (folio, 135.0),
            (actual_client_name, 95.0),
            (customer_phone, 90.0),
            (device_description, 100.0),
            (brand, 78.0),
            (model, 94.0),
            (imei, 120.0),
            (imei2, 115.0),
            (serial_number, 112.0),
            (failure_description, 88.0),
            (diagnosis, 75.0),
            (status, 55.0),
            (f"CL{client_number}" if client_number is not None else "", 105.0),
            (f"EQ{device_number}" if device_number is not None else "", 105.0),
        ]

        score = _score_fields(query, fields)

        all_fields = [value for value, _ in fields]
        if query_tokens and _contains_all_tokens(query_tokens, all_fields):
            score = max(score, 86.0)

        if score <= 0:
            continue

        results.append(
            SearchResult(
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
            )
        )

    return results


def _sort_results(results: list[SearchResult]) -> list[SearchResult]:
    type_priority = {
        RESULT_SERVICE_ORDER: 3,
        RESULT_DEVICE: 2,
        RESULT_CLIENT: 1,
    }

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
    """
    Ejecuta una búsqueda inteligente sobre las entidades principales.

    La búsqueda es local y no modifica datos. Los filtros por entidad
    permiten reutilizar el motor desde distintas vistas o desde el futuro
    asistente de eShokFix.
    """

    query = normalize_text(search_text)

    if not query:
        return []

    if limit <= 0:
        return []

    query_tokens = _tokens(query)

    connection = get_connection()

    try:
        results: list[SearchResult] = []

        if include_clients:
            results.extend(
                _search_clients(connection, query, query_tokens)
            )

        if include_devices:
            results.extend(
                _search_devices(connection, query, query_tokens)
            )

        if include_service_orders:
            results.extend(
                _search_service_orders(connection, query, query_tokens)
            )

        return _sort_results(results)[:limit]

    finally:
        connection.close()


def search_clients(search_text: str, *, limit: int = 50) -> list[SearchResult]:
    """Atajo para buscar solamente clientes."""

    return search(
        search_text,
        limit=limit,
        include_clients=True,
        include_devices=False,
        include_service_orders=False,
    )


def search_devices(search_text: str, *, limit: int = 50) -> list[SearchResult]:
    """Atajo para buscar solamente equipos."""

    return search(
        search_text,
        limit=limit,
        include_clients=False,
        include_devices=True,
        include_service_orders=False,
    )


def search_service_orders(search_text: str, *, limit: int = 50) -> list[SearchResult]:
    """Atajo para buscar solamente expedientes."""

    return search(
        search_text,
        limit=limit,
        include_clients=False,
        include_devices=False,
        include_service_orders=True,
    )


__all__ = [
    "SearchResult",
    "RESULT_CLIENT",
    "RESULT_DEVICE",
    "RESULT_SERVICE_ORDER",
    "normalize_text",
    "normalize_compact",
    "search",
    "search_clients",
    "search_devices",
    "search_service_orders",
]
