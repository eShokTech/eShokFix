import json

from app.services.config_service import get_setting, set_setting


MAIN_CURRENCY_SETTING = "main_currency_code"
ENABLED_CURRENCIES_SETTING = "enabled_currency_codes"
EXCHANGE_RATES_SETTING = "currency_exchange_rates"
LEGACY_USD_RATE_SETTING = "usd_exchange_rate"


# Catálogo base para Latinoamérica, Caribe y Estados Unidos.
# El catálogo pertenece al sistema. La configuración del negocio decide
# cuáles monedas están habilitadas y cuál es la moneda principal.
CURRENCY_CATALOG = {
    "MXN": {"name": "Peso mexicano", "symbol": "$", "region": "México"},
    "USD": {"name": "Dólar estadounidense", "symbol": "$", "region": "Estados Unidos"},
    "CAD": {"name": "Dólar canadiense", "symbol": "$", "region": "Canadá"},
    "GTQ": {"name": "Quetzal", "symbol": "Q", "region": "Guatemala"},
    "BZD": {"name": "Dólar beliceño", "symbol": "$", "region": "Belice"},
    "HNL": {"name": "Lempira", "symbol": "L", "region": "Honduras"},
    "NIO": {"name": "Córdoba", "symbol": "C$", "region": "Nicaragua"},
    "CRC": {"name": "Colón costarricense", "symbol": "₡", "region": "Costa Rica"},
    "PAB": {"name": "Balboa", "symbol": "B/.", "region": "Panamá"},
    "CUP": {"name": "Peso cubano", "symbol": "$", "region": "Cuba"},
    "DOP": {"name": "Peso dominicano", "symbol": "RD$", "region": "República Dominicana"},
    "COP": {"name": "Peso colombiano", "symbol": "$", "region": "Colombia"},
    "VES": {"name": "Bolívar", "symbol": "Bs.", "region": "Venezuela"},
    "PEN": {"name": "Sol", "symbol": "S/", "region": "Perú"},
    "BOB": {"name": "Boliviano", "symbol": "Bs", "region": "Bolivia"},
    "CLP": {"name": "Peso chileno", "symbol": "$", "region": "Chile"},
    "ARS": {"name": "Peso argentino", "symbol": "$", "region": "Argentina"},
    "UYU": {"name": "Peso uruguayo", "symbol": "$U", "region": "Uruguay"},
    "PYG": {"name": "Guaraní", "symbol": "₲", "region": "Paraguay"},
    "BRL": {"name": "Real brasileño", "symbol": "R$", "region": "Brasil"},
    "GYD": {"name": "Dólar guyanés", "symbol": "$", "region": "Guyana"},
    "SRD": {"name": "Dólar surinamés", "symbol": "$", "region": "Surinam"},
    "HTG": {"name": "Gourde", "symbol": "G", "region": "Haití"},
    "JMD": {"name": "Dólar jamaiquino", "symbol": "$", "region": "Jamaica"},
    "TTD": {"name": "Dólar de Trinidad y Tobago", "symbol": "TT$", "region": "Trinidad y Tobago"},
    "BSD": {"name": "Dólar bahameño", "symbol": "$", "region": "Bahamas"},
    "BBD": {"name": "Dólar barbadense", "symbol": "Bds$", "region": "Barbados"},
    "XCD": {"name": "Dólar del Caribe Oriental", "symbol": "EC$", "region": "Caribe Oriental"},
}

DEFAULT_MAIN_CURRENCY = "MXN"
DEFAULT_ENABLED_CURRENCIES = ("MXN", "USD")


def get_currency_catalog() -> dict[str, dict[str, str]]:
    return dict(CURRENCY_CATALOG)


def get_main_currency() -> str:
    code = (get_setting(MAIN_CURRENCY_SETTING, DEFAULT_MAIN_CURRENCY) or DEFAULT_MAIN_CURRENCY).strip().upper()
    return code if code in CURRENCY_CATALOG else DEFAULT_MAIN_CURRENCY


def get_enabled_currencies() -> list[str]:
    raw = get_setting(ENABLED_CURRENCIES_SETTING, None)
    if not raw:
        return list(DEFAULT_ENABLED_CURRENCIES)
    try:
        values = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return list(DEFAULT_ENABLED_CURRENCIES)
    if not isinstance(values, list):
        return list(DEFAULT_ENABLED_CURRENCIES)

    enabled = []
    for value in values:
        code = str(value).strip().upper()
        if code in CURRENCY_CATALOG and code not in enabled:
            enabled.append(code)

    main = get_main_currency()
    if main not in enabled:
        enabled.insert(0, main)
    return enabled or [main]


def set_main_currency(code: str) -> str:
    code = (code or "").strip().upper()
    if code not in CURRENCY_CATALOG:
        raise ValueError("La moneda principal no existe en el catálogo de eShokFix.")
    set_setting(MAIN_CURRENCY_SETTING, code)
    return code


def set_enabled_currencies(codes: list[str]) -> list[str]:
    normalized = []
    for value in codes:
        code = str(value).strip().upper()
        if code not in CURRENCY_CATALOG:
            raise ValueError(f"La moneda {code} no existe en el catálogo de eShokFix.")
        if code not in normalized:
            normalized.append(code)

    main = get_main_currency()
    if main not in normalized:
        normalized.insert(0, main)
    if not normalized:
        normalized = [main]

    set_setting(ENABLED_CURRENCIES_SETTING, json.dumps(normalized, ensure_ascii=False))
    return normalized


def get_exchange_rates() -> dict[str, float]:
    rates: dict[str, float] = {get_main_currency(): 1.0}
    raw = get_setting(EXCHANGE_RATES_SETTING, None)

    if raw:
        try:
            values = json.loads(raw)
            if isinstance(values, dict):
                for code, value in values.items():
                    code = str(code).strip().upper()
                    rate = float(value)
                    if code in CURRENCY_CATALOG and rate > 0:
                        rates[code] = rate
        except (TypeError, ValueError, json.JSONDecodeError):
            pass

    # Compatibilidad con la configuración anterior del POS.
    if "USD" not in rates:
        legacy = get_setting(LEGACY_USD_RATE_SETTING, None)
        if legacy:
            try:
                rate = float(legacy)
                if rate > 0:
                    rates["USD"] = rate
            except (TypeError, ValueError):
                pass

    return rates


def get_exchange_rate(code: str, base_currency: str | None = None) -> float:
    code = (code or "").strip().upper()
    base = (base_currency or get_main_currency()).strip().upper()
    if code not in CURRENCY_CATALOG or base not in CURRENCY_CATALOG:
        raise ValueError("La moneda indicada no existe en el catálogo.")
    if code == base:
        return 1.0

    if base != get_main_currency():
        raise ValueError(
            "El tipo de cambio solo puede consultarse respecto a la moneda principal configurada."
        )

    rates = get_exchange_rates()
    rate = rates.get(code)
    if rate is None or rate <= 0:
        raise ValueError(f"No hay tipo de cambio configurado para {code} respecto a {base}.")
    return rate


def set_exchange_rate(code: str, rate: float, base_currency: str | None = None) -> float:
    code = (code or "").strip().upper()
    base = (base_currency or get_main_currency()).strip().upper()
    if code not in CURRENCY_CATALOG or base not in CURRENCY_CATALOG:
        raise ValueError("La moneda indicada no existe en el catálogo.")
    if base != get_main_currency():
        raise ValueError(
            "El tipo de cambio solo puede configurarse respecto a la moneda principal."
        )
    if code == base:
        if abs(float(rate) - 1.0) > 0.000001:
            raise ValueError("La moneda principal siempre debe tener tipo de cambio 1.")
        return 1.0

    normalized = float(rate)
    if normalized <= 0:
        raise ValueError("El tipo de cambio debe ser mayor que cero.")

    rates = get_exchange_rates()
    rates[code] = normalized
    set_setting(EXCHANGE_RATES_SETTING, json.dumps(rates, ensure_ascii=False, sort_keys=True))

    # Conservamos la clave anterior durante la transición para instalaciones
    # que todavía consulten el valor USD antiguo.
    if code == "USD":
        set_setting(LEGACY_USD_RATE_SETTING, str(normalized))

    return normalized
