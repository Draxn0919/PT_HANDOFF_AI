import re
import unicodedata
import logging

from src.db.connection import log_error

logger = logging.getLogger(__name__)

FRACTIONS_MAP = {
    "medio": 0.5,
    "media": 0.5,
    "un cuarto": 0.25,
    "cuarto": 0.25,
    "un tercio": 0.333,
    "tercio": 0.333,
    "tres cuartos": 0.75,
}

DAYS_MAP = {
    "lunes":     "Lunes",
    "monday":    "Lunes",
    "lun":       "Lunes",
    "mon":       "Lunes",

    "martes":    "Martes",
    "tuesday":   "Martes",
    "mar":       "Martes",
    "tue":       "Martes",

    "miercoles": "Miercoles",
    "wednesday": "Miercoles",
    "mie":       "Miercoles",
    "wed":       "Miercoles",

    "jueves":    "Jueves",
    "thursday":  "Jueves",
    "jue":       "Jueves",
    "thu":       "Jueves",

    "viernes":   "Viernes",
    "friday":    "Viernes",
    "vie":       "Viernes",
    "fri":       "Viernes",

    "sabado":    "Sabado",
    "saturday":  "Sabado",
    "sab":       "Sabado",
    "sat":       "Sabado",

    "domingo":   "Domingo",
    "sunday":    "Domingo",
    "dom":       "Domingo",
    "sun":       "Domingo",
}

NULL_STRINGS = {"", "null", "none", "na", "n/a", "nan", "-", "--"}

REQUIRED_FIELDS = {"store_id", "store_name", "email"}

FIELD_DEFAULTS = {
    "owner_name":               None,
    "phone":                    None,
    "city":                     None,
    "address":                  None,
    "address_pin_lat":          None,
    "address_pin_lng":          None,
    "category":                 None,
    "years_operating":          None,
    "monthly_orders_avg":       None,
    "average_ticket_usd":       None,
    "payment_methods":          None,
    "schedule_open":            None,
    "schedule_close":           None,
    "schedule_days":            None,
    "menu_items_count":         None,
    "has_rappialiados_access":  False,
    "has_portal_partners_access": False,
    "onboarding_status":        "pendiente",
    "commission_rate_pct":      None,
    "support_channel":          None,
    "notes":                    None,
    "meeting_date":             None,
    "meeting_time":             None,
    "meeting_link":             None,
}

def _parse_years_operating(raw: str, store_id: str) -> float | None:
    if not raw or not raw.strip():
        return None

    s = raw.lower().strip()

    # Caso 1: "3 años y 6 meses" → número mixto
    match = re.search(r"(\d+)\s*años?\s*y\s*(\d+)\s*mes", s)
    if match:
        num_years = int(match.group(1))
        num_months = int(match.group(2))
        return round(num_years + num_months / 12, 2)

    # Caso 2: "4 años y medio" → años + fracción en texto
    match = re.search(r"(\d+)\s*años?\s*y\s*(.+)", s)
    if match:
        num_years = int(match.group(1))
        fraccion_texto = match.group(2).strip()
        for palabra, valor in FRACTIONS_MAP.items():
            if palabra in fraccion_texto:
                return round(num_years + valor, 2)
        logger.warning(
            "store_id=%s: fracción no reconocida '%s', guardando parte entera %d",
            store_id, fraccion_texto, num_years
        )
        return float(num_years)

    # Caso 3: "6 meses", "3 meses", "18 meses" → solo meses
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*mes", s)
    if match:
        num_months = float(match.group(1).replace(",", "."))
        result = round(num_months / 12, 2)
        logger.info(
            "store_id=%s: '%s' interpretado como %s meses → %.2f años",
            store_id, raw, num_months, result
        )
        return result

    # Caso 4: "2;;años", "8años", "2,5 años", "5" → extracción numérica pura
    cleaned = re.sub(r"[^\d,\.]", "", s)
    cleaned = cleaned.replace(",", ".")
    cleaned = re.sub(r"\.{2,}", "", cleaned)

    if not cleaned:
        log_error(store_id, "years_operating", "no convertible a número", raw)
        return None

    try:
        return float(cleaned)
    except ValueError:
        log_error(store_id, "years_operating", "ValueError al convertir", raw)
        return None

def _standar_phone_number(raw: str) -> str | None:
    if not raw or not raw.strip():
        return None
    
    digits = re.sub(r"\D", "", raw)

    if len(digits) == 12 and digits.startswith("57"):
        return f"+{digits}"
    if len(digits) == 10:
        return f"+57{digits}"
    if len(digits) == 11 and digits.startswith("0"):
        return f"+57{digits[1:]}"

    logger.warning("Teléfono con formato no reconocido: '%s' → dígitos: '%s'", raw, digits)
    return f"+{digits}"

def _strip_accents(day:str)-> str:
    return unicodedata.normalize("NFD", day).encode("ascii", "ignore").decode().lower().strip()

def _parse_days(days:str) -> list[str]:
    if not days or not days.strip():
        return []

    parts = re.split(r"[;,.:/|]+", days)
    result = []

    for p in parts:
        normalized = _strip_accents(p)
        if normalized in DAYS_MAP:
            result.append(DAYS_MAP[normalized])
        elif p.strip():
            result.append(p.strip().capitalize())
    return result

def _register_discardedRows(records: list[dict]) -> tuple[list[dict], int]:
    valid = []
    error_count = 0

    for row in records:
        store_id = row.get("store_id")

        if not store_id or store_id.lower() in NULL_STRINGS:
            log_error(
                store_id= "UNKNOWN",
                field= "store_id",
                reason = "tore_id vacío o nulo — fila descartada",
                raw_value = row
            )
            error_count += 1

            logger.error(
                "Fila descartada — store_id inválido | store_name='%s' | email='%s'",
                row.get("store_name", ""),
                row.get("email", ""),
            )
            continue

        valid.append(row)
 
    logger.info(
        "_register_discarded_rows → válidas: %d | descartadas: %d",
        len(valid), error_count,
    )
    return valid, error_count

def _is_null(value)-> bool:
    if value is None:
        return True
    if isinstance(value, str) and value.strip().lower() in NULL_STRINGS:
        return True
    return False

def _clean_nulls(row: dict, store_id: str) -> dict:
    for field, default in FIELD_DEFAULTS.items():
        value = row.get(field)

        if _is_null(value):
            row[field] = default
            logger.debug(
                "store_id=%s: campo '%s' vacío/nulo → default %s",
                store_id, field, default,
            )
        elif isinstance(value, str):
            row[field] = value.strip()
    
    for field in REQUIRED_FIELDS:
        if _is_null(row.get(field)):
            log_error(
                store_id=store_id or "UNKNOWN",
                field=field,
                reason=f"campo obligatorio '{field}' vacío o nulo",
                raw_value=row.get(field),
            )
 
    return row

def validate_and_clean(records: list[dict]) -> tuple[list[dict], int]:

    #paso 1 - eliminar filas sin store_id
    valid_records, error_count = _register_discardedRows(records)
    logger.info(
        "Paso 1: validación de store_id → válidas: %d | descartadas: %d",
        len(valid_records), error_count,
    )

    cleaned_records: list[dict] = []

    for row in valid_records:
        store_id = row["store_id"]

        #paso 2 - limpiar nulos y espacios
        row = _clean_nulls(row, store_id)

        #paso 3 - parsear años operando
        raw_years = row["years_operating"]
        if isinstance(raw_years, str):
            row["years_operating"] = _parse_years_operating(raw_years, store_id)

        #paso 4 - estandarizar teléfono
        raw_phone = row["phone"]
        if isinstance(raw_phone, str):
            row["phone"] = _standar_phone_number(raw_phone)

        #paso 5 - normalizar días de operación
        raw_days = row["schedule_days"]
        if isinstance(raw_days, str):
            row["schedule_days"] = _parse_days(raw_days)

        cleaned_records.append(row)
    
    logger.info("Datos validados y limpiados: %d registros", len(cleaned_records))
    return cleaned_records, error_count