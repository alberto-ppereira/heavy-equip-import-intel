"""Ingestão das importações a partir da base de dados bruta oficial do MDIC (CSV).

Fonte: https://www.gov.br/mdic/pt-br/assuntos/comercio-exterior/estatisticas/base-de-dados-bruta
- Um arquivo por ano: IMP_YYYY.csv (separador ';'), com todas as NCMs do Brasil.
- O script baixa cada arquivo em streaming (sem gravar em disco), mantém só as
  NCMs dos grupos SH 8427 e 8429 e, ao mesmo tempo, soma os totais do arquivo
  inteiro (linhas, FOB, kg) para a conciliação com IMP_TOTAIS_CONFERENCIA.csv.
- Também carrega as tabelas auxiliares (NCM, PAIS, VIA, URF, UF) e o arquivo
  de totais de conferência, sem transformação (todas as colunas como STRING).

Carga no BigQuery por load job com WRITE_TRUNCATE (idempotente; compatível com o sandbox).

Uso: python ingestion/comex_csv.py --start 2015 --end 2026
"""
import argparse
import csv
import io
import os
import time
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation

import requests
from google.cloud import bigquery

from bq import PROJECT, client, load_rows, log_run, new_run_id

BASE = "https://balanca.mdic.gov.br/balanca/bd"
HEADINGS = ("8427", "8429")
HEADERS = {"User-Agent": "Mozilla/5.0 (portfolio data pipeline)"}

# O servidor balanca.mdic.gov.br envia uma cadeia de certificados incompleta
# (sem o certificado intermediário). Navegadores completam a cadeia sozinhos;
# o Python não. Solução mantendo a verificação TLS ativa: um bundle de CAs
# (certifi + intermediário oficial), gerado por scripts/build_ca_bundle.sh e
# indicado em MDIC_CA_BUNDLE.
_bundle = os.getenv("MDIC_CA_BUNDLE")
if _bundle and not os.path.isabs(_bundle):  # caminho relativo à raiz do projeto
    _bundle = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), _bundle)
SSL_VERIFY = _bundle or True

RAW_SCHEMA = [
    bigquery.SchemaField("ano", "INT64", mode="REQUIRED"),
    bigquery.SchemaField("mes", "INT64", mode="REQUIRED"),
    bigquery.SchemaField("co_ncm", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("co_unid", "STRING"),
    bigquery.SchemaField("co_pais", "STRING"),
    bigquery.SchemaField("sg_uf_ncm", "STRING"),
    bigquery.SchemaField("co_via", "STRING"),
    bigquery.SchemaField("co_urf", "STRING"),
    bigquery.SchemaField("qt_estat", "NUMERIC"),
    bigquery.SchemaField("kg_liquido", "NUMERIC"),
    bigquery.SchemaField("vl_fob", "NUMERIC"),
    bigquery.SchemaField("vl_frete", "NUMERIC"),
    bigquery.SchemaField("vl_seguro", "NUMERIC"),
    bigquery.SchemaField("source_file", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("loaded_at", "TIMESTAMP", mode="REQUIRED"),
]

TOTALS_SCHEMA = [
    bigquery.SchemaField("ano", "INT64", mode="REQUIRED"),
    bigquery.SchemaField("linhas", "INT64"),
    bigquery.SchemaField("vl_fob", "NUMERIC"),
    bigquery.SchemaField("kg_liquido", "NUMERIC"),
    bigquery.SchemaField("linhas_filtradas", "INT64"),
    bigquery.SchemaField("loaded_at", "TIMESTAMP"),
]


def num(value: str) -> str | None:
    value = (value or "").strip()
    if value == "":
        return None
    try:
        return str(Decimal(value.replace(",", ".")))
    except InvalidOperation:
        return None


def decoded_lines(resp):
    """Converte o stream de bytes em linhas de texto (tolerante a encoding)."""
    for raw in resp.iter_lines(chunk_size=1024 * 1024):
        if raw:
            yield raw.decode("utf-8", errors="replace")


def clean_header(header: list[str]) -> list[str]:
    return [h.strip().lstrip("﻿").lstrip("ï»¿").strip('"').upper() for h in header]


def get_with_retry(url: str, stream: bool, tries: int = 3, wait: int = 10):
    for attempt in range(1, tries + 1):
        try:
            r = requests.get(url, stream=stream, timeout=300, headers=HEADERS,
                             verify=SSL_VERIFY)
            r.raise_for_status()
            return r
        except requests.RequestException as exc:
            print(f"  tentativa {attempt} falhou: {exc}")
            if attempt == tries:
                raise
            time.sleep(wait)


def process_year(year: int, loaded_at: str) -> tuple[list[dict], dict]:
    fname = f"IMP_{year}.csv"
    url = f"{BASE}/comexstat-bd/ncm/{fname}"
    print(f"[comex] {fname}: baixando e filtrando...")
    t0 = time.time()
    rows, total_lines, total_fob, total_kg = [], 0, Decimal(0), Decimal(0)
    with get_with_retry(url, stream=True) as resp:
        reader = csv.reader(decoded_lines(resp), delimiter=";")
        header = clean_header(next(reader))
        idx = {name: i for i, name in enumerate(header)}
        for rec in reader:
            if not rec:
                continue
            total_lines += 1
            total_fob += Decimal(num(rec[idx["VL_FOB"]]) or 0)
            total_kg += Decimal(num(rec[idx["KG_LIQUIDO"]]) or 0)
            ncm = rec[idx["CO_NCM"]].strip().zfill(8)
            if not ncm.startswith(HEADINGS):
                continue
            rows.append({
                "ano": int(rec[idx["CO_ANO"]]),
                "mes": int(rec[idx["CO_MES"]]),
                "co_ncm": ncm,
                "co_unid": rec[idx["CO_UNID"]].strip(),
                "co_pais": rec[idx["CO_PAIS"]].strip(),
                "sg_uf_ncm": rec[idx["SG_UF_NCM"]].strip(),
                "co_via": rec[idx["CO_VIA"]].strip(),
                "co_urf": rec[idx["CO_URF"]].strip(),
                "qt_estat": num(rec[idx["QT_ESTAT"]]),
                "kg_liquido": num(rec[idx["KG_LIQUIDO"]]),
                "vl_fob": num(rec[idx["VL_FOB"]]),
                "vl_frete": num(rec[idx["VL_FRETE"]]),
                "vl_seguro": num(rec[idx["VL_SEGURO"]]),
                "source_file": fname,
                "loaded_at": loaded_at,
            })
    totals = {"ano": year, "linhas": total_lines, "vl_fob": str(total_fob),
              "kg_liquido": str(total_kg), "linhas_filtradas": len(rows),
              "loaded_at": loaded_at}
    print(f"  {total_lines:,} linhas no arquivo, {len(rows):,} dos grupos 8427/8429 "
          f"({time.time() - t0:.0f}s)")
    return rows, totals


def load_generic_csv(url: str, table: str, loaded_at: str,
                     keep=lambda row: True) -> int:
    """Carrega um CSV auxiliar como está (colunas STRING, nomes em minúsculas)."""
    resp = get_with_retry(url, stream=False)
    content = resp.content
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    reader = csv.reader(io.StringIO(text), delimiter=";")
    header = [h.lower() for h in clean_header(next(reader))]
    out = []
    for rec in reader:
        if not rec:
            continue
        row = {h: (rec[i].strip() if i < len(rec) else None) for i, h in enumerate(header)}
        if keep(row):
            row["loaded_at"] = loaded_at
            out.append(row)
    schema = [bigquery.SchemaField(h, "STRING") for h in header]
    schema.append(bigquery.SchemaField("loaded_at", "TIMESTAMP"))
    n = load_rows(table, out, schema, write_disposition="WRITE_TRUNCATE")
    print(f"[aux] {table}: {n} linhas | colunas: {', '.join(header)}")
    return n


def main(start: int, end: int) -> None:
    run_id = new_run_id()
    period = f"{start}-{end}"
    loaded_at = datetime.now(timezone.utc).isoformat()
    try:
        all_rows, all_totals = [], []
        for year in range(start, end + 1):
            rows, totals = process_year(year, loaded_at)
            all_rows.extend(rows)
            all_totals.append(totals)

        job_config = bigquery.LoadJobConfig(
            schema=RAW_SCHEMA,
            write_disposition="WRITE_TRUNCATE",
            range_partitioning=bigquery.RangePartitioning(
                field="ano", range_=bigquery.PartitionRange(start=2015, end=2031, interval=1)),
            clustering_fields=["co_ncm", "co_pais"],
        )
        job = client().load_table_from_json(
            all_rows, f"{PROJECT}.raw.comex_import_raw", job_config=job_config)
        job.result()
        n = job.output_rows or 0
        load_rows("ops.comex_file_totals", all_totals, TOTALS_SCHEMA, "WRITE_TRUNCATE")
        print(f"[comex] raw.comex_import_raw: {n:,} linhas carregadas")

        load_generic_csv(f"{BASE}/tabelas/NCM.csv", "raw.aux_ncm", loaded_at,
                         keep=lambda r: (r.get("co_ncm") or "").zfill(8).startswith(HEADINGS))
        load_generic_csv(f"{BASE}/tabelas/PAIS.csv", "raw.aux_pais", loaded_at)
        load_generic_csv(f"{BASE}/tabelas/VIA.csv", "raw.aux_via", loaded_at)
        load_generic_csv(f"{BASE}/tabelas/URF.csv", "raw.aux_urf", loaded_at)
        load_generic_csv(f"{BASE}/tabelas/UF.csv", "raw.aux_uf", loaded_at)
        load_generic_csv(f"{BASE}/comexstat-bd/ncm/IMP_TOTAIS_CONFERENCIA.csv",
                         "raw.aux_imp_totais_conferencia", loaded_at)

        log_run(run_id, "comex_csv", period, n, "success")
    except Exception as exc:
        log_run(run_id, "comex_csv", period, 0, "error", repr(exc))
        raise


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--start", type=int, default=2015)
    p.add_argument("--end", type=int, default=date.today().year)
    a = p.parse_args()
    main(a.start, a.end)
