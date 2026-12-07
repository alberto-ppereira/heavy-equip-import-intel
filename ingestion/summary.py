"""Resumo analítico para escrever os achados (títulos do painel e README).

Uso: python ingestion/summary.py   (imprime tabelas compactas no terminal)
"""
from bq import PROJECT, client

M = f"`{PROJECT}.marts`"
QUERIES = {
    "1. Mercado anual por grupo (2026 = jan-out)": f"""
        SELECT grupo, EXTRACT(YEAR FROM periodo) AS ano,
               ROUND(SUM(vl_fob)/1e6, 1) AS fob_usd_mi,
               ROUND(SUM(kg_liquido)/1e6, 1) AS mil_t,
               ROUND(SAFE_DIVIDE(SUM(vl_fob), SUM(kg_liquido)), 2) AS usd_kg,
               ROUND(SAFE_DIVIDE(SUM(vl_cif), SUM(vl_fob)), 3) AS cif_fob,
               ROUND(SAFE_DIVIDE(SUM(vl_frete), SUM(kg_liquido)), 3) AS frete_kg,
               ROUND(SUM(cif_brl_proxy)/1e6, 0) AS cif_brl_mi
        FROM {M}.vw_mercado_mensal GROUP BY 1, 2 ORDER BY 1, 2""",
    "2. Jan-out 2026 x jan-out 2025": f"""
        SELECT grupo,
               ROUND(SUM(IF(EXTRACT(YEAR FROM periodo)=2025, vl_fob, 0))/1e6, 1) AS fob_2025_jo,
               ROUND(SUM(IF(EXTRACT(YEAR FROM periodo)=2026, vl_fob, 0))/1e6, 1) AS fob_2026_jo,
               ROUND(SAFE_DIVIDE(SUM(IF(EXTRACT(YEAR FROM periodo)=2026, vl_fob, 0)),
                                 SUM(IF(EXTRACT(YEAR FROM periodo)=2025, vl_fob, 0))) - 1, 3) AS var
        FROM {M}.vw_mercado_mensal
        WHERE EXTRACT(MONTH FROM periodo) <= 10 GROUP BY 1 ORDER BY 1""",
    "3. Concentração por origem (HHI) e principal origem": f"""
        SELECT grupo, ano, ROUND(hhi) AS hhi, n_origens, principal_origem,
               ROUND(share_principal, 3) AS share
        FROM {M}.vw_concentracao_anual ORDER BY 1, 2""",
    "4. Top 5 origens 2025": f"""
        SELECT grupo, rank_origem, pais, ROUND(vl_fob/1e6, 1) AS fob_usd_mi,
               ROUND(share_fob, 3) AS share, ROUND(preco_usd_kg, 2) AS usd_kg
        FROM {M}.vw_top5_origens WHERE ano = 2025 ORDER BY 1, 2""",
    "5. Top 6 UFs 2025": f"""
        SELECT grupo, uf, uf_nome, ROUND(vl_fob/1e6, 1) AS fob_usd_mi, ROUND(share_fob, 3) AS share
        FROM {M}.vw_uf_anual WHERE ano = 2025
        QUALIFY ROW_NUMBER() OVER (PARTITION BY grupo ORDER BY vl_fob DESC) <= 6
        ORDER BY 1, 4 DESC""",
    "6. Via e top URFs 2025 (dois grupos juntos)": f"""
        SELECT via, urf, ROUND(SUM(vl_fob)/1e6, 1) AS fob_usd_mi,
               ROUND(SAFE_DIVIDE(SUM(vl_cif), SUM(vl_fob)), 3) AS cif_fob
        FROM {M}.vw_entrada_anual WHERE ano = 2025
        GROUP BY 1, 2 ORDER BY 3 DESC LIMIT 8""",
    "7. Correlação câmbio x FOB mensal (2015-2026)": f"""
        SELECT grupo, ROUND(CORR(CAST(fx_medio AS FLOAT64), CAST(vl_fob AS FLOAT64)), 2) AS corr_fx_fob,
               ROUND(CORR(CAST(fx_medio AS FLOAT64), CAST(kg_liquido AS FLOAT64)), 2) AS corr_fx_kg
        FROM {M}.vw_mercado_mensal GROUP BY 1 ORDER BY 1""",
    "8. Unidades estatísticas por SH4": f"""
        SELECT sh4, co_unid, COUNT(*) AS linhas
        FROM `{PROJECT}.staging.comex_import` GROUP BY 1, 2 ORDER BY 1, 3 DESC""",
}


def main() -> None:
    bq = client()
    for title, sql in QUERIES.items():
        rows = list(bq.query(sql).result())
        print(f"\n## {title}")
        if not rows:
            print("(sem linhas)")
            continue
        cols = list(rows[0].keys())
        print(" | ".join(cols))
        for r in rows:
            print(" | ".join(str(r[c]) for c in cols))


if __name__ == "__main__":
    main()
