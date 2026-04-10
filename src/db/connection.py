from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from functools import lru_cache
from src.config.settings import settings


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    """Se crea la conexion al engine de Postgres"""
    url = (
        f"postgresql+psycopg2://{settings.pg_user}:{settings.pg_password}"
        f"@{settings.pg_host}:{settings.pg_port}/{settings.pg_db}"
    )
    return create_engine(url, pool_size=5, max_overflow=2)


def init_schema() -> None:
    """Crea las tablas si no existen. Se llama al inicio del DAG."""
    import pathlib
    sql_path = pathlib.Path(__file__).parent / "schema.sql"
    ddl = sql_path.read_text()
    with get_engine().begin() as conn:
        conn.execute(text(ddl))


def log_error(store_id: str, field: str, reason: str, raw_value: str) -> None:
    with get_engine().begin() as conn:
        conn.execute(text("""
            INSERT INTO etl_error_log (store_id, field, reason, raw_value)
            VALUES (:sid, :field, :reason, :raw)
        """), {"sid": store_id, "field": field, "reason": reason, "raw": str(raw_value)})