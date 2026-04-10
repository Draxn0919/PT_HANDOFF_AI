import pandas as pd
import logging
from src.config.settings import settings

logger = logging.getLogger(__name__)

def extract_csv(path: str) -> tuple[list[dict], dict]:
    """
    Lee el CSV y devuelve:
    - lista de dicts (una por fila, todo como string para no perder datos sucios)
    - metadata de extracción
    """

    path =settings.csv_input_path

    df = pd.read_csv(path, dtype=str, keep_default_na=False)

    metadata = {
        "source": path,
        "total_rows": len(df),
        "columns": list(df.columns),
        "extracted_at": pd.Timestamp.now().isoformat()
    }

    records = df.to_dict("records")
    logger.info("Extraidas %d filas desde %s", len(records), path)
    return records, metadata