from __future__ import annotations
import logging
import sys
import os

# Para que Airflow encuentre src/ en el path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from airflow.decorators import dag, task
from airflow.utils.dates import days_ago

logger = logging.getLogger(__name__)

@dag(
    dag_id="etl_aliados_handoff",
    description="Pipeline ETL completo para aliados de Handoff AI",
    schedule="@daily",
    start_date=days_ago(1),
    catchup=False,
    tags=["etl", "handoff", "rappi"],
)
def etl_aliados_pipeline():

    @task()
    def init_db_task():
        """Crea las tablas si no existen."""
        from src.db.connection import init_schema
        init_schema()
        logger.info("Schema inicializado correctamente")

    @task()
    def extract_task() -> dict:
        """Lee el CSV y retorna registros + metadata."""
        from src.etl.extract import extract_csv
        from src.config.settings import settings
        records, metadata = extract_csv(settings.csv_input_path)
        return {"records": records, "metadata": metadata}

    @task()
    def validate_task(extracted: dict) -> dict:
        """Limpia y valida los datos crudos."""
        from src.etl.validate import validate_and_clean
        records = extracted["records"]
        clean_records, error_count = validate_and_clean(records)
        return {
            "clean_records": clean_records,
            "error_count": error_count,
            "total_extracted": extracted["metadata"]["total_rows"],
        }

    @task()
    def transform_task(validated: dict) -> dict:
        """Transforma datos: separa meetings, calcula is_ready_for_handoff."""
        from src.etl.transform import transform
        store_rows, meeting_rows = transform(validated["clean_records"])
        return {
            "store_rows": store_rows,
            "meeting_rows": meeting_rows,
            "error_count": validated["error_count"],
            "total_extracted": validated["total_extracted"],
        }

    @task()
    def load_task(transformed: dict, **context) -> int:
        """Hace upsert en PostgreSQL y registra el log de ejecución."""
        from src.etl.load import load
        dag_run_id = context["run_id"]
        rows_loaded = load(
            store_rows=transformed["store_rows"],
            meeting_rows=transformed["meeting_rows"],
            dag_run_id=dag_run_id,
            rows_extracted=transformed["total_extracted"],
            rows_errored=transformed["error_count"],
        )
        return rows_loaded

    @task()
    def archive_task(**context):
        """Sube el CSV original a S3/LocalStack como backup."""
        from src.etl.archive import archive_to_s3
        from src.config.settings import settings
        dag_run_id = context["run_id"]
        uri = archive_to_s3(settings.csv_input_path, dag_run_id)
        logger.info("CSV archivado en: %s", uri)
        return uri

    # ── Wiring del DAG ──────────────────────────────────
    init   = init_db_task()
    raw    = extract_task()
    valid  = validate_task(raw)
    transf = transform_task(valid)

    # load y archive corren en paralelo después del transform
    loaded   = load_task(transf)
    archived = archive_task()

    init >> raw >> valid >> transf >> [loaded, archived]


etl_aliados_pipeline()