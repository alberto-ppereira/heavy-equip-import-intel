"""Carga dos CSVs exportados do Google Trends para o BigQuery.

O Google Trends não tem API pública gratuita; os CSVs são exportados pela
interface (trends.google.com.br) e salvos em data/trends/:
  - multiTimeline*.csv : interesse ao longo do tempo (vários termos, mesma escala)
  - geoMap*.csv        : interesse por estado (um arquivo por termo)
Os valores são índices relativos de 0 a 100, não volumes de busca.

Uso: python ingestion/trends_csv.py            (lê ../data/trends)
Tabelas: raw.trends_time (substituída) e raw.trends_uf (substituída).
"""
import csv
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from google.cloud import bigquery

from bq import load_rows, log_run, new_run_id

DIR = Path(__file__).resolve().parent.parent / "data" / "trends"
TIME_HEAD = {"mês", "mes", "month", "semana", "week", "dia", "day", "tempo", "time"}
GEO_HEAD = {"região", "regiao", "region", "sub-região", "sub-regiao", "subregion", "estado"}


def read_rows(path: Path):
    raw = path.read_bytes()
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    return list(csv.reader(text.splitlines()))


def header_index(rows, names):
    for i, r in enumerate(rows):
        if r and r[0].strip().lower() in names and len(r) > 1:
            return i
    raise ValueError("cabeçalho não encontrado")


def term(col: str) -> str:
    return col.split(":")[0].strip().lower()


def value(v: str):
    v = v.strip()
    if v in ("", "-"):
        return None
    if v.startswith("<"):
        return 0.5  # "<1" no Trends: interesse abaixo de 1
    return float(v.replace(",", "."))


def parse_date(s: str) -> str:
    s = s.strip()
    for fmt in ("%Y-%m", "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            pass
    m = re.match(r"(\d{4})-(\d{2})", s)
    if m:
        return f"{m.group(1)}-{m.group(2)}-01"
    raise ValueError(f"data não reconhecida: {s}")


def main() -> tuple[int, int]:
    run_id = new_run_id()
    loaded_at = datetime.now(timezone.utc).isoformat()
    t_rows, g_rows = [], []
    try:
        for f in sorted(DIR.glob("*.csv")):
            rows = read_rows(f)
            first = " ".join(rows[0]).lower() if rows else ""
            try:
                h = header_index(rows, TIME_HEAD)
                cols = [term(c) for c in rows[h][1:]]
                for r in rows[h + 1:]:
                    if len(r) < 2 or not r[0].strip():
                        continue
                    for c, v in zip(cols, r[1:]):
                        t_rows.append({"data": parse_date(r[0]), "termo": c, "interesse": value(v),
                                       "arquivo": f.name, "loaded_at": loaded_at})
                print(f"[trends] {f.name}: tempo, termos {cols}")
                continue
            except ValueError:
                pass
            h = header_index(rows, GEO_HEAD)
            cols = [term(c) for c in rows[h][1:]]
            periodo = re.findall(r"\(([^)]*)\)", ",".join(rows[h][1:]))
            for r in rows[h + 1:]:
                if len(r) < 2 or not r[0].strip():
                    continue
                for c, v in zip(cols, r[1:]):
                    g_rows.append({"uf_nome": r[0].strip(), "termo": c, "interesse": value(v),
                                   "periodo_ref": periodo[0] if periodo else None,
                                   "arquivo": f.name, "loaded_at": loaded_at})
            print(f"[trends] {f.name}: estados, termos {cols}")

        if not t_rows or not g_rows:
            raise RuntimeError("faltam arquivos: preciso de 1 multiTimeline e de geoMap por termo")
        t_schema = [bigquery.SchemaField("data", "DATE"), bigquery.SchemaField("termo", "STRING"),
                    bigquery.SchemaField("interesse", "FLOAT64"), bigquery.SchemaField("arquivo", "STRING"),
                    bigquery.SchemaField("loaded_at", "TIMESTAMP")]
        g_schema = [bigquery.SchemaField("uf_nome", "STRING"), bigquery.SchemaField("termo", "STRING"),
                    bigquery.SchemaField("interesse", "FLOAT64"), bigquery.SchemaField("periodo_ref", "STRING"),
                    bigquery.SchemaField("arquivo", "STRING"), bigquery.SchemaField("loaded_at", "TIMESTAMP")]
        n1 = load_rows("raw.trends_time", t_rows, t_schema)
        n2 = load_rows("raw.trends_uf", g_rows, g_schema)
        log_run(run_id, "trends_csv", "manual", n1 + n2, "success")
        print(f"[trends] raw.trends_time: {n1} linhas | raw.trends_uf: {n2} linhas")
        return n1, n2
    except Exception as exc:
        log_run(run_id, "trends_csv", "manual", 0, "error", repr(exc))
        raise


if __name__ == "__main__":
    if len(sys.argv) > 1:
        DIR = Path(sys.argv[1])
    main()
