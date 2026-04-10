import logging
from pathlib import Path

import boto3

from src.config.settings import settings

logger = logging.getLogger(__name__)


def archive_to_s3(csv_path: str, dag_run_id: str) -> str:
    s3 = boto3.client(
        "s3",
        endpoint_url=settings.aws_endpoint_url,
        aws_access_key_id=settings.aws_access_key_id,
        aws_secret_access_key=settings.aws_secret_access_key,
    )

    filename = Path(csv_path).name
    key = f"raw/{dag_run_id}/{filename}"
    bucket = settings.s3_bucket

    s3.upload_file(csv_path, bucket, key)

    uri = f"s3://{bucket}/{key}"
    logger.info("Archivo subido a %s", uri)
    return uri
