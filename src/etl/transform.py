import re
import logging
from datetime import datetime, timezone

from src.db.connection import log_error

logger = logging.getLogger(__name__)


def _parse_payment_methods(raw: str) -> list[str]:
    if not raw or not raw.strip():
        return []

    methods = re.split(r"[;,.:/|]+", raw)
    return [m.strip().capitalize() for m in methods if m.strip()]


def _calc_is_ready_for_handoff(status: str, Mdate: str | None) -> bool:
    today = datetime.today().date()

    if not status or not status.strip():
        return False

    if Mdate is None:
        parsed_date = None
    else:
        try:
            parsed_date = datetime.strptime(Mdate.strip(), "%Y-%m-%d").date()
        except ValueError:
            parsed_date = None

    if status == "completado" and parsed_date is not None and parsed_date >= today:
        return True
    if status == "en_proceso" and parsed_date is not None and parsed_date >= today:
        return True
    if status == "completado" and parsed_date is not None and parsed_date < today:
        return True

    return False


def _format_timestamp(rawDate: str, rawTime: str) -> str | None:
    if not rawDate or not rawDate.strip():
        return None

    if not rawTime or not rawTime.strip():
        rawTime = "00:00"

    try:
        date_part = datetime.strptime(rawDate.strip(), "%Y-%m-%d").date()
        time_part = datetime.strptime(rawTime.strip(), "%H:%M").time()
        combined = datetime.combine(date_part, time_part)
        combined_utc = combined.replace(tzinfo=timezone.utc)
        return combined_utc.isoformat()
    except ValueError as e:
        log_error(
            store_id="UNKNOWN",
            field="meeting_date/time",
            reason=f"Error al formatear timestamp: {e}",
            raw_value=f"{rawDate} {rawTime}",
        )
        return None


def transform_record(record: dict) -> dict:
    transformed = record.copy()
    transformed["payment_methods"] = _parse_payment_methods(record.get("payment_methods", ""))
    transformed["is_ready_for_handoff"] = _calc_is_ready_for_handoff(
        record.get("onboarding_status", ""), record.get("meeting_date")
    )
    transformed["scheduled_at"] = _format_timestamp(
        record.get("meeting_date", ""), record.get("meeting_time", "")
    )
    return transformed


# Campos que no van en la tabla stores (se extraen para meetings)
_MEETING_FIELDS = {"meeting_date", "meeting_time", "meeting_link", "scheduled_at"}


def transform(records: list[dict]) -> tuple[list[dict], list[dict]]:
    store_rows: list[dict] = []
    meeting_rows: list[dict] = []

    for record in records:
        transformed = transform_record(record)

        # Construir meeting_row si hay scheduled_at
        scheduled_at = transformed.get("scheduled_at")
        if scheduled_at:
            meeting_rows.append({
                "store_id": transformed["store_id"],
                "scheduled_at": scheduled_at,
                "meeting_link": transformed.get("meeting_link"),
                "status": "scheduled",
            })

        # Construir store_row sin los campos de meeting
        store_row = {k: v for k, v in transformed.items() if k not in _MEETING_FIELDS}
        store_rows.append(store_row)

    logger.info(
        "Transform → %d store_rows, %d meeting_rows",
        len(store_rows), len(meeting_rows),
    )
    return store_rows, meeting_rows