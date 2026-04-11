import json
import logging
from datetime import datetime, timezone

from sqlalchemy import text

from src.db.connection import get_engine

logger = logging.getLogger(__name__)

# Campos del dict que se mapean directamente a columnas de stores
_STORE_COLUMNS = [
    "store_id", "store_name", "owner_name", "phone", "email",
    "city", "address", "category", "years_operating",
    "monthly_orders_avg", "average_ticket_usd", "payment_methods",
    "schedule_open", "schedule_close", "schedule_days",
    "menu_items_count", "has_rappialiados_access", "has_portal_partners_access",
    "onboarding_status", "is_ready_for_handoff", "commission_rate_pct",
    "support_channel", "notes",
]

# Columnas que reciben el UPDATE en el ON CONFLICT (todas menos store_id y created_at)
_UPDATE_COLS = [c for c in _STORE_COLUMNS if c != "store_id"]

_UPSERT_SQL = text(f"""
    INSERT INTO stores (
        {", ".join(_STORE_COLUMNS)},
        lat, lng, updated_at
    ) VALUES (
        {", ".join(f":{c}" for c in _STORE_COLUMNS)},
        :lat, :lng, NOW()
    )
    ON CONFLICT (store_id) DO UPDATE SET
        {", ".join(f"{c} = EXCLUDED.{c}" for c in _UPDATE_COLS)},
        lat = EXCLUDED.lat,
        lng = EXCLUDED.lng,
        updated_at = NOW()
""")

_INSERT_MEETING_SQL = text("""
    INSERT INTO meetings (store_id, scheduled_at, meeting_link, status)
    VALUES (:store_id, :scheduled_at, :meeting_link, :status)
    ON CONFLICT (store_id, scheduled_at) DO UPDATE SET
        meeting_link = EXCLUDED.meeting_link,
        status = CASE
            WHEN meetings.status = 'scheduled' THEN EXCLUDED.status
            ELSE meetings.status
        END
""")

_INSERT_RUN_SQL = text("""
    INSERT INTO etl_runs (dag_run_id, rows_extracted, rows_with_errors, status)
    VALUES (:dag_run_id, :rows_extracted, :rows_with_errors, 'running')
    RETURNING run_id
""")

_UPDATE_RUN_SQL = text("""
    UPDATE etl_runs
    SET rows_loaded = :rows_loaded, ended_at = NOW(), status = :status
    WHERE run_id = :run_id
""")


def _safe_int(val) -> int | None:
    if val is None:
        return None
    try:
        return int(float(val))
    except (ValueError, TypeError):
        return None


def _safe_float(val) -> float | None:
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None


def _safe_bool(val) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().upper() == "TRUE"
    return False


def _build_store_params(row: dict) -> dict:
    return {
        "store_id":                   row.get("store_id"),
        "store_name":                 row.get("store_name"),
        "owner_name":                 row.get("owner_name"),
        "phone":                      row.get("phone"),
        "email":                      row.get("email"),
        "city":                       row.get("city"),
        "address":                    row.get("address"),
        "lat":                        _safe_float(row.get("address_pin_lat")),
        "lng":                        _safe_float(row.get("address_pin_lng")),
        "category":                   row.get("category"),
        "years_operating":            _safe_float(row.get("years_operating")),
        "monthly_orders_avg":         _safe_int(row.get("monthly_orders_avg")),
        "average_ticket_usd":         _safe_float(row.get("average_ticket_usd")),
        "payment_methods":            json.dumps(row.get("payment_methods", [])),
        "schedule_open":              row.get("schedule_open") or None,
        "schedule_close":             row.get("schedule_close") or None,
        "schedule_days":              json.dumps(row.get("schedule_days", [])),
        "menu_items_count":           _safe_int(row.get("menu_items_count")),
        "has_rappialiados_access":    _safe_bool(row.get("has_rappialiados_access")),
        "has_portal_partners_access": _safe_bool(row.get("has_portal_partners_access")),
        "onboarding_status":          row.get("onboarding_status"),
        "is_ready_for_handoff":       bool(row.get("is_ready_for_handoff", False)),
        "commission_rate_pct":        _safe_float(row.get("commission_rate_pct")),
        "support_channel":            row.get("support_channel"),
        "notes":                      row.get("notes"),
    }


def load(
    store_rows: list[dict],
    meeting_rows: list[dict],
    dag_run_id: str,
    rows_extracted: int,
    rows_errored: int,
) -> int:
    engine = get_engine()

    with engine.begin() as conn:
        # Registrar inicio de ejecución
        result = conn.execute(_INSERT_RUN_SQL, {
            "dag_run_id": dag_run_id,
            "rows_extracted": rows_extracted,
            "rows_with_errors": rows_errored,
        })
        run_id = result.scalar_one()
        logger.info("ETL run %d iniciado (dag_run_id=%s)", run_id, dag_run_id)

        # Upsert stores
        rows_loaded = 0
        for row in store_rows:
            params = _build_store_params(row)
            conn.execute(_UPSERT_SQL, params)
            rows_loaded += 1

        logger.info("Stores upserted: %d", rows_loaded)

        # Insert meetings
        meetings_inserted = 0
        for m in meeting_rows:
            conn.execute(_INSERT_MEETING_SQL, m)
            meetings_inserted += 1

        logger.info("Meetings inserted: %d", meetings_inserted)

        # Actualizar ejecución
        status = "success" if rows_errored == 0 else "partial"
        conn.execute(_UPDATE_RUN_SQL, {
            "rows_loaded": rows_loaded,
            "status": status,
            "run_id": run_id,
        })
        logger.info("ETL run %d finalizado: status=%s", run_id, status)

    return rows_loaded
