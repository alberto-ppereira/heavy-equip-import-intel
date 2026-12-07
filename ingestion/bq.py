"""Funções de carga no BigQuery compatíveis com o sandbox.

O sandbox não aceita DML nem streaming, então toda escrita usa load jobs:
- WRITE_TRUNCATE para substituir uma tabela (idempotente);
- WRITE_APPEND para o log de execuções.
Credenciais: variável GOOGLE_APPLICATION_CREDENTIALS (chave JSON da conta de serviço).
"""
import os
import uuid
from datetime import datetime, timezone

from dotenv import load_dotenv
from google.cloud import bigquery

load_dotenv()
PROJECT = os.environ["GCP_PROJECT_ID"]
LOCATION = os.getenv("BQ_LOCATION", "US")


def client() -> bigquery.Client:
    return bigquery.Client(project=PROJECT, location=LOCATION)


def load_rows(table: str, rows: list[dict], schema: list[bigquery.SchemaField],
              write_disposition: str = "WRITE_TRUNCATE") -> int:
    """Carrega uma lista de dicionários em `dataset.tabela` via load job."""
    table_id = f"{PROJECT}.{table}"
    job_config = bigquery.LoadJobConfig(
        schema=schema,
        write_disposition=write_disposition,
        create_disposition="CREATE_IF_NEEDED",
    )
    job = client().load_table_from_json(rows, table_id, job_config=job_config)
    job.result()  # aguarda e levanta exceção em caso de erro
    return job.output_rows or 0


LOG_SCHEMA = [
    bigquery.SchemaField("run_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("source", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("period", "STRING"),
    bigquery.SchemaField("rows_loaded", "INT64"),
    bigquery.SchemaField("status", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("message", "STRING"),
    bigquery.SchemaField("logged_at", "TIMESTAMP", mode="REQUIRED"),
]


def new_run_id() -> str:
    return uuid.uuid4().hex[:12]


def log_run(run_id: str, source: str, period: str, rows_loaded: int,
            status: str, message: str = "") -> None:
    row = {
        "run_id": run_id,
        "source": source,
        "period": period,
        "rows_loaded": rows_loaded,
        "status": status,
        "message": message[:1000],
        "logged_at": datetime.now(timezone.utc).isoformat(),
    }
    load_rows("ops.pipeline_log", [row], LOG_SCHEMA, write_disposition="WRITE_APPEND")
