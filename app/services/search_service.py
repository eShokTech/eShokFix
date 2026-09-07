"""
Motor de búsqueda inteligente de eShokFix.

B4.1.3: búsqueda local, rápida y determinista para clientes, equipos
Y expedientes.

Regla principal del motor:
    FILTRADO -> decide qué resultados pertenecen a la consulta.
    RANKING  -> decide únicamente el orden de esos resultados.

La búsqueda genérica usa el contexto completo de cada entidad y permite
combinar información relacionada. Por ejemplo, un equipo puede coincidir
por el nombre del cliente + modelo, y un expediente por cliente + equipo.
No modifica datos y no depende de ninguna vista de Qt.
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


def _normalize_phone(value: str | None) -> str:
    """Devuelve únicamente dígitos para comparar teléfonos."""

    if value is None:
        return ""
    return re.sub(r"\D", "", str(value))


def _tokens(value: str | None) -> list[str]:
    normalized = normalize_text(value)
    if not normalized:
        return []
    return normalized.split()


def _query_identifier(query: str) -> tuple[str | None, int | None]:
    """Detecta CL, EQ y ORD antes de ejecutar una búsqueda genérica."""

    for result_type, pattern in _IDENTIFIER_PATTERNS.items():
        match = pattern.fullmatch(query)
        if match:
            return result_type, int(match.group(1))

    return None, None


def _matches_tokens(query_tokens: list[str], values: list[str | None]) -> bool:
    """
    Determina si una entidad satisface TODOS los tokens de la consulta.

    Cada token puede encontrarse en un campo diferente. Esto permite, por
    ejemplo, que "alexis iphone" coincida con un equipo cuyo cliente sea
    Alexis y cuyo modelo sea iPhone 15 Pro.
    """

    if not query_tokens:
        return False

    normalized_values = [normalize_text(value) for value in values if value]
    normalized_values = [value for value in normalized_values if value]

    if not normalized_values:
        return False

    combined = " ".join(normalized_values)
    return all(token in combined for token in query_tokens)


def _token_match_strength(token: str, values: list[str | None]) -> float:
    """Devuelve una fuerza de coincidencia para ordenar resultados."""

    normalized_token = normalize_text(token)
    if not normalized_token:
        return 0.0

    best = 0.0

    for value in values:
        normalized = normalize_text(value)
        if not normalized:
            continue

        words = normalized.split()

        if normalized == normalized_token:
            best = max(best, 100.0)
        elif normalized_token in words:
            best = max(best, 92.0)
        elif any(word.startswith(normalized_token) for word in words):
            best = max(best, 82.0)
        elif normalized_token in normalized:
            best = max(best, 70.0)

    return best


def _score_context(
    query: str,
    fields: list[tuple[str | None, float]],
) -> float:
    """
    Puntúa un contexto que YA fue aceptado por el filtro.

    El score nunca decide si el resultado entra. Solo establece su posición.
    Los pesos permiten favorecer identificadores y campos principales.
    """

    query_normalized = normalize_text(query)
    query_tokens = _tokens(query_normalized)

    if not query_tokens:
        return 0.0

    values = [value for value, _ in fields]
    score = 0.0

    for token in query_tokens:
        token_best = 0.0

        for value, weight in fields:
            strength = _token_match_strength(token, [value])
            if strength:
                token_best = max(token_best, weight * (strength / 100.0))

        score += token_best

    if len(query_tokens) > 1:
        score += 20.0 * len(query_tokens)

    if query_normalized in normalize_text(" ".join(v or "" for v in values)):
        score += 15.0

    return round(score, 4)


def _phone_matches(query: str, values: list[str | None]) -> bool:
    """Comprueba un teléfono ignorando espacios, guiones y otros separadores."""

    query_phone = _normalize_phone(query)
    if len(query_phone) < 7:
        return False

    for value in values:
        value_phone = _normalize_phone(value)
        if not value_phone:
            continue
        if value_phone == query_phone:
            return True
        if query_phone in value_phone or value_phone in query_phone:
            return True

    return False


def _identifier_score(query: str, identifier: str, exact: float) -> float:
    """Score alto para una coincidencia directa de identificador."""

    if normalize_compact(query) == normalize_compact(identifier):
        return exact
    return 0.0


def _load_clients(connection):
    return connection.execute(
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


def _load_devices(connection):
    return connection.execute(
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


def _load_service_orders(connection):
    return connection.execute(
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


def _client_result(row, score: float) -> SearchResult:
    (
        client_id,
        name,
        phone,
        whatsapp,
        email,
        client_number,
        is_active,
    ) = row

    return SearchResult(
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


def _device_result(row, score: float) -> SearchResult:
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

    subtitle_parts = []
    if imei:
        subtitle_parts.append(f"IMEI: {imei}")
    if client_name:
        subtitle_parts.append(f"Cliente: {client_name}")

    return SearchResult(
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


def _service_order_result(row, score: float) -> SearchResult:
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

    return SearchResult(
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


def _search_by_client_identifier(
    connection,
    client_number: int,
    include_clients: bool,
    include_devices: bool,
    include_service_orders: bool,
) -> list[SearchResult]:
    """Busca CLn y devuelve el cliente y sus entidades relacionadas."""

    clients = _load_clients(connection)
    devices = _load_devices(connection)
    orders = _load_service_orders(connection)

    matching_client_ids = {
        row[0]
        for row in clients
        if row[5] == client_number
    }

    results = []

    if include_clients:
        for row in clients:
            if row[0] in matching_client_ids:
                results.append(_client_result(row, 1000.0))

    if include_devices:
        for row in devices:
            if row[1] in matching_client_ids:
                results.append(_device_result(row, 800.0))

    if include_service_orders:
        for row in orders:
            if row[2] in matching_client_ids:
                results.append(_service_order_result(row, 700.0))

    return results


def _search_by_device_identifier(
    connection,
    device_number: int,
    include_devices: bool,
    include_service_orders: bool,
) -> list[SearchResult]:
    """Busca EQn. EQ es relativo al cliente, por lo que devuelve todas las coincidencias."""

    devices = _load_devices(connection)
    orders = _load_service_orders(connection)

    matching_device_ids = {
        row[0]
        for row in devices
        if row[7] == device_number
    }

    results = []

    if include_devices:
        for row in devices:
            if row[0] in matching_device_ids:
                results.append(_device_result(row, 1000.0))

    if include_service_orders:
        for row in orders:
            if row[5] if False else False:
                pass
            if row[3] in matching_device_ids:
                results.append(_service_order_result(row, 800.0))

    return results


def _search_by_order_identifier(
    connection,
    order_number: int,
    include_service_orders: bool,
) -> list[SearchResult]:
    """Busca ORD/ORDEN por número exacto."""

    if not include_service_orders:
        return []

    orders = _load_service_orders(connection)
    expected = f"ORD-{order_number:05d}"

    results = []
    for row in orders:
        if normalize_compact(row[1]) == normalize_compact(expected):
            results.append(_service_order_result(row, 1200.0))

    return results


def _search_generic(
    connection,
    query: str,
    query_tokens: list[str],
    include_clients: bool,
    include_devices: bool,
    include_service_orders: bool,
) -> list[SearchResult]:
    """
    Búsqueda genérica con filtrado progresivo.

    - Un token: basta con que aparezca en algún campo del contexto.
    - Varios tokens: TODOS deben aparecer en el contexto de la entidad.
    - Los campos relacionados forman parte del contexto de equipos y órdenes.
    """

    clients = _load_clients(connection)
    devices = _load_devices(connection)
    orders = _load_service_orders(connection)
    results = []

    multi_token = len(query_tokens) > 1

    if include_clients:
        for row in clients:
            client_id, name, phone, whatsapp, email, client_number, _ = row
            fields = [
                (name, 100.0),
                (phone, 85.0),
                (whatsapp, 85.0),
                (email, 80.0),
                (f"CL{client_number}", 120.0),
            ]
            values = [value for value, _ in fields]

            if multi_token:
                matches = _matches_tokens(query_tokens, values)
            else:
                matches = any(
                    _token_match_strength(token, values) > 0
                    for token in query_tokens
                )

            if not matches:
                continue

            score = _score_context(query, fields)
            if _phone_matches(query, [phone, whatsapp]):
                score += 80.0

            results.append(_client_result(row, score))

    if include_devices:
        for row in devices:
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

            code = f"EQ{device_number}" if device_number is not None else ""
            client_code = f"CL{client_number}" if client_number is not None else ""

            fields = [
                (brand, 90.0),
                (model, 105.0),
                (f"{brand or ''} {model or ''}", 110.0),
                (imei, 125.0),
                (imei2, 120.0),
                (serial_number, 115.0),
                (code, 120.0),
                (client_name, 65.0),
                (client_code, 70.0),
            ]
            values = [value for value, _ in fields]

            if multi_token:
                matches = _matches_tokens(query_tokens, values)
            else:
                matches = any(
                    _token_match_strength(token, values) > 0
                    for token in query_tokens
                )

            if not matches:
                continue

            score = _score_context(query, fields)
            if client_name and any(
                normalize_text(token) in normalize_text(client_name)
                for token in query_tokens
            ):
                score += 12.0

            results.append(_device_result(row, score))

    if include_service_orders:
        for row in orders:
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
            client_code = f"CL{client_number}" if client_number is not None else ""
            device_code = f"EQ{device_number}" if device_number is not None else ""
            device_description = " ".join(
                value.strip()
                for value in [brand or "", model or ""]
                if value and value.strip()
            )

            fields = [
                (folio, 135.0),
                (actual_client_name, 100.0),
                (device_description, 110.0),
                (brand, 90.0),
                (model, 105.0),
                (imei, 125.0),
                (imei2, 120.0),
                (serial_number, 115.0),
                (failure_description, 95.0),
                (diagnosis, 85.0),
                (status, 55.0),
                (client_code, 110.0),
                (device_code, 110.0),
                (customer_phone, 85.0),
            ]
            values = [value for value, _ in fields]

            if multi_token:
                matches = _matches_tokens(query_tokens, values)
            else:
                matches = any(
                    _token_match_strength(token, values) > 0
                    for token in query_tokens
                ) or _phone_matches(query, [customer_phone])

            if not matches:
                continue

            score = _score_context(query, fields)
            if _phone_matches(query, [customer_phone]):
                score += 80.0

            results.append(_service_order_result(row, score))

    return results


def _sort_results(results: list[SearchResult]) -> list[SearchResult]:
    """Ordena sin eliminar candidatos ya aceptados por el filtro."""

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
            result.record_id,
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

    Los identificadores CL/EQ/ORD usan rutas exactas y relacionales.
    Las demás consultas usan filtrado progresivo por todos los tokens.
    """

    query = normalize_text(search_text)

    if not query or limit <= 0:
        return []

    query_tokens = _tokens(query)
    identifier_type, identifier_number = _query_identifier(query)
    connection = get_connection()

    try:
        if identifier_type == RESULT_CLIENT and identifier_number is not None:
            results = _search_by_client_identifier(
                connection,
                identifier_number,
                include_clients,
                include_devices,
                include_service_orders,
            )
        elif identifier_type == RESULT_DEVICE and identifier_number is not None:
            results = _search_by_device_identifier(
                connection,
                identifier_number,
                include_devices,
                include_service_orders,
            )
        elif identifier_type == RESULT_SERVICE_ORDER and identifier_number is not None:
            results = _search_by_order_identifier(
                connection,
                identifier_number,
                include_service_orders,
            )
        else:
            results = _search_generic(
                connection,
                query,
                query_tokens,
                include_clients,
                include_devices,
                include_service_orders,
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
    """Atajo para buscar solamente expedientes/órdenes."""

    return search(
        search_text,
        limit=limit,
        include_clients=False,
        include_devices=False,
        include_service_orders=True,
    )
