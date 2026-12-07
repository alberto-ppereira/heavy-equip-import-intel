"""Teste da API do Comex Stat: consulta um ano e salva a resposta bruta.

Objetivo: confirmar o formato real da resposta (caminho das linhas e nomes dos
campos) antes de definir a tabela raw e a normalização. Não grava no BigQuery.

Uso: python ingestion/comex_probe.py --year 2024
Saída: data/raw/comex_import_<ano>.json e um resumo no terminal.
"""
import argparse
import json
import os
import time
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()
BASE = os.getenv("COMEX_API_BASE", "https://api-comexstat.mdic.gov.br")
HEADINGS = ["8427", "8429"]  # empilhadeiras/paleteiras; terraplenagem


def build_body(year: int) -> dict:
    # A API não aceita períodos que atravessam anos: uma consulta por ano.
    return {
        "flow": "import",
        "monthDetail": True,
        "period": {"from": f"{year}-01", "to": f"{year}-12"},
        "filters": [{"filter": "heading", "values": HEADINGS}],
        "details": ["ncm", "country", "state", "via", "urf"],
        "metrics": ["metricFOB", "metricKG", "metricStatistic",
                    "metricFreight", "metricInsurance", "metricCIF"],
    }


def fetch(year: int, tries: int = 3, wait: int = 10) -> dict:
    headers = {"Accept": "application/json",
               "User-Agent": "Mozilla/5.0 (portfolio data pipeline)"}
    for attempt in range(1, tries + 1):
        try:
            r = requests.post(f"{BASE}/general", params={"language": "pt"},
                              json=build_body(year), headers=headers, timeout=120)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as exc:
            print(f"[comex] tentativa {attempt} falhou: {exc}")
            if attempt == tries:
                raise
            time.sleep(wait)
    return {}


def find_rows(payload):
    """Procura a lista de linhas em formatos conhecidos (data.list ou lista direta)."""
    data = payload.get("data", payload) if isinstance(payload, dict) else payload
    if isinstance(data, dict) and "list" in data:
        return data["list"]
    while isinstance(data, list) and len(data) == 1 and isinstance(data[0], list):
        data = data[0]
    return data if isinstance(data, list) else []


def main(year: int) -> None:
    payload = fetch(year)
    out = Path("data/raw")
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"comex_import_{year}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    rows = find_rows(payload)
    print(f"[comex] resposta salva em {path}")
    print(f"[comex] chaves no topo: {list(payload.keys()) if isinstance(payload, dict) else type(payload).__name__}")
    print(f"[comex] linhas encontradas: {len(rows)}")
    if rows:
        print("[comex] campos da primeira linha:", list(rows[0].keys()))
        print("[comex] exemplo:", json.dumps(rows[0], ensure_ascii=False))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--year", type=int, default=2024)
    main(p.parse_args().year)
