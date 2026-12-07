"""Extração do câmbio (BCB SGS série 1: dólar comercial, venda, diário).

Consulta ano a ano (o SGS limita consultas diárias a janelas de até 10 anos)
e substitui a tabela raw.fx_usd_sgs1 inteira (carga idempotente).

Uso: python ingestion/sgs.py --start 2015 --end 2025
"""
import argparse
import time
from datetime import date, datetime, timezone
from decimal import Decimal

import requests
from google.cloud import bigquery

from bq import load_rows, log_run, new_run_id

SERIE = 1
URL = f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{SERIE}/dados"
SCHEMA = [
    bigquery.SchemaField("data_cotacao", "DATE", mode="REQUIRED"),
    bigquery.SchemaField("valor", "NUMERIC", mode="REQUIRED"),
    bigquery.SchemaField("loaded_at", "TIMESTAMP", mode="REQUIRED"),
]


def fetch_year(year: int, tries: int = 3, wait: int = 10) -> list[dict]:
    end = min(date(year, 12, 31), date.today())
    params = {
        "formato": "json",
        "dataInicial": f"01/01/{year}",
        "dataFinal": end.strftime("%d/%m/%Y"),
    }
    for attempt in range(1, tries + 1):
        try:
            r = requests.get(URL, params=params, timeout=60,
                             headers={"Accept": "application/json"})
            r.raise_for_status()
            return r.json()
        except requests.RequestException:
            if attempt == tries:
                raise
            time.sleep(wait)
    return []


def main(start: int, end: int) -> None:
    run_id = new_run_id()
    period = f"{start}-{end}"
    loaded_at = datetime.now(timezone.utc).isoformat()
    try:
        rows = []
        for year in range(start, end + 1):
            for item in fetch_year(year):
                rows.append({
                    "data_cotacao": datetime.strptime(item["data"], "%d/%m/%Y").date().isoformat(),
                    "valor": str(Decimal(item["valor"])),
                    "loaded_at": loaded_at,
                })
            time.sleep(1)  # pausa curta entre chamadas
        n = load_rows("raw.fx_usd_sgs1", rows, SCHEMA, write_disposition="WRITE_TRUNCATE")
        log_run(run_id, "sgs", period, n, "success")
        print(f"[sgs] {n} linhas carregadas ({period}).")
    except Exception as exc:  # registra a falha e propaga
        log_run(run_id, "sgs", period, 0, "error", repr(exc))
        raise


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=2015)
    p.add_argument("--end", type=int, default=date.today().year)
    a = p.parse_args()
    main(a.start, a.end)
