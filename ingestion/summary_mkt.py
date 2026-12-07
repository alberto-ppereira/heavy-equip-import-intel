"""Resumo da frente de Marketing (calendário e busca por estado).

Uso: python ingestion/summary_mkt.py
"""
from bq import PROJECT, client

M = f"`{PROJECT}.marts`"
QUERIES = {
    "1. Calendário: índice de importação (China) x índice de busca": f"""
        SELECT grupo, mes, mes_nome, ROUND(indice_importacao, 2) AS imp, ROUND(indice_busca, 2) AS busca
        FROM {M}.vw_calendario_marketing ORDER BY grupo, mes""",
    "2. Busca por termo: meses de pico e de vale": f"""
        SELECT termo, mes, ROUND(indice_busca, 2) AS indice, anos
        FROM {M}.vw_sazonalidade_busca
        QUALIFY ROW_NUMBER() OVER (PARTITION BY termo ORDER BY indice_busca DESC) <= 2
             OR ROW_NUMBER() OVER (PARTITION BY termo ORDER BY indice_busca) <= 2
        ORDER BY termo, indice DESC""",
    "3. Estados: interesse de busca x participação nas importações da China (2023-2025)": f"""
        SELECT termo, uf, interesse, ROUND(share_importacao_china, 3) AS share_imp
        FROM {M}.vw_busca_uf
        QUALIFY ROW_NUMBER() OVER (PARTITION BY termo ORDER BY interesse DESC) <= 8
        ORDER BY termo, interesse DESC""",
    "4. Estados sem código (conferência do mapeamento)": f"""
        SELECT DISTINCT termo, uf_nome FROM {M}.vw_busca_uf WHERE uf IS NULL""",
    "5. Tendência anual da busca (média do índice no ano)": f"""
        SELECT termo, EXTRACT(YEAR FROM data) AS ano, ROUND(AVG(interesse), 1) AS media
        FROM `{PROJECT}.raw.trends_time` GROUP BY 1, 2 ORDER BY 1, 2""",
}

bq = client()
for title, sql in QUERIES.items():
    rows = list(bq.query(sql).result())
    print(f"\n## {title}")
    if not rows:
        print("(sem linhas)"); continue
    cols = list(rows[0].keys())
    print(" | ".join(cols))
    for r in rows:
        print(" | ".join(str(r[c]) for c in cols))
