"""Executa os arquivos SQL do projeto em ordem e registra o custo de cada um.

Uso: python ingestion/run_sql.py            (roda 10_, 20_ e 90_)
     python ingestion/run_sql.py 00_ddl.sql (roda um arquivo específico)

Para cada arquivo, mostra os bytes processados (documentação de custo) e, no
final, imprime a tabela ops.quality_checks.
"""
import sys
from pathlib import Path

from bq import PROJECT, client

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
DEFAULT = ["10_staging.sql", "20_marts.sql", "25_marketing.sql", "90_quality.sql"]


def run_file(bq, name: str) -> None:
    sql = (SQL_DIR / name).read_text(encoding="utf-8")
    job = bq.query(sql)
    job.result()
    total = 0
    for child in bq.list_jobs(parent_job=job.job_id):
        total += child.total_bytes_processed or 0
    total = total or (job.total_bytes_processed or 0)
    print(f"[sql] {name}: OK | {total / 1024**2:,.2f} MB processados")


def create_procedure(bq) -> None:
    """Empacota 10/20/90 numa procedure (ops.sp_refresh) que o n8n chama com CALL."""
    body = "\n".join((SQL_DIR / n).read_text(encoding="utf-8") for n in DEFAULT)
    ddl = (f"CREATE OR REPLACE PROCEDURE `{PROJECT}.ops.sp_refresh`()\n"
           f"BEGIN\n{body}\nEND;")
    bq.query(ddl).result()
    print("[sql] procedure ops.sp_refresh atualizada")


def main(files: list[str]) -> None:
    bq = client()
    for name in files:
        run_file(bq, name)
    if files == DEFAULT:
        create_procedure(bq)
    if "90_quality.sql" in files:
        print("\n[qualidade]")
        rows = bq.query(
            f"SELECT * FROM `{PROJECT}.ops.quality_checks` ORDER BY check_name, detalhe"
        ).result()
        for r in rows:
            print(f"  {r.status:8} {r.check_name:24} {r.detalhe:28} {r.valor}")


if __name__ == "__main__":
    main(sys.argv[1:] or DEFAULT)
