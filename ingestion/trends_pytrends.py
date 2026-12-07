"""Coleta automática do Google Trends (bibliotecas não oficiais).

Usa o pytrends-modern (sucessor mantido do pytrends, mesma interface, modo
HTTP); se ele não estiver instalado, tenta o pytrends original (arquivado em
abr/2025). O modo navegador do pytrends-modern não é usado: exige login na
conta Google e cobre só a região mundial. Se o Google bloquear (erro 429),
o script para e orienta a exportação manual.

Saída: CSVs em data/trends/ no mesmo formato da exportação manual, para que
trends_csv.py faça a carga no BigQuery (um único caminho de carga).

Uso:  pip install pytrends-modern
      python ingestion/trends_pytrends.py
      python ingestion/trends_csv.py
"""
import sys
import time
from pathlib import Path

try:
    from pytrends_modern import TrendReq
    BIBLIOTECA = "pytrends-modern"
except ImportError:
    from pytrends.request import TrendReq
    BIBLIOTECA = "pytrends"

DIR = Path(__file__).resolve().parent.parent / "data" / "trends"
TERMOS = ["empilhadeira", "paleteira", "retroescavadeira", "pá carregadeira"]
PERIODO_TEMPO = "2016-01-01 2026-11-30"   # > 5 anos: o Trends devolve dados mensais
PERIODO_UF = "2021-01-01 2026-11-30"
ESPERA = 20          # segundos entre requisições
TENTATIVAS = 3


def com_retentativa(func, descricao):
    for i in range(1, TENTATIVAS + 1):
        try:
            return func()
        except Exception as exc:  # pytrends levanta erros genéricos no 429
            msg = str(exc)
            print(f"[pytrends] {descricao}: tentativa {i} falhou ({msg[:80]})")
            if i == TENTATIVAS:
                print("\n[pytrends] O Google bloqueou a coleta automática.")
                print("Use a exportação manual (trends.google.com.br) e salve os CSVs em data/trends/.")
                sys.exit(1)
            time.sleep(ESPERA * 3 * i)


def salvar_tempo(df):
    df = df.drop(columns=[c for c in df.columns if c == "isPartial"])
    linhas = ["Categoria: Todas as categorias", "",
              "Mês," + ",".join(f"{t}: (Brasil)" for t in df.columns)]
    for idx, row in df.iterrows():
        linhas.append(idx.strftime("%Y-%m") + "," + ",".join(str(int(v)) for v in row.values))
    (DIR / "multiTimeline.csv").write_text("\n".join(linhas), encoding="utf-8")
    print(f"[pytrends] multiTimeline.csv: {len(df)} meses, termos {list(df.columns)}")


def salvar_uf(df, termo):
    ref = PERIODO_UF.replace(" ", " - ")
    linhas = ["Categoria: Todas as categorias", "", f"Região,{termo}: ({ref})"]
    for nome, row in df.iterrows():
        linhas.append(f"{nome},{int(row[termo])}")
    nome_arq = "geoMap_" + termo.replace(" ", "_").replace("á", "a") + ".csv"
    (DIR / nome_arq).write_text("\n".join(linhas), encoding="utf-8")
    print(f"[pytrends] {nome_arq}: {len(df)} estados")


def main():
    DIR.mkdir(parents=True, exist_ok=True)
    print(f"[trends] biblioteca: {BIBLIOTECA}")
    pt = TrendReq(hl="pt-BR", tz=180)

    def tempo():
        pt.build_payload(TERMOS, timeframe=PERIODO_TEMPO, geo="BR")
        return pt.interest_over_time()
    df = com_retentativa(tempo, "série no tempo")
    if df.empty:
        print("[pytrends] série vazia: confira os termos"); sys.exit(1)
    salvar_tempo(df)

    for termo in TERMOS:
        time.sleep(ESPERA)

        def uf(t=termo):
            pt.build_payload([t], timeframe=PERIODO_UF, geo="BR")
            return pt.interest_by_region(resolution="REGION", inc_low_vol=True)
        salvar_uf(com_retentativa(uf, f"estados ({termo})"), termo)

    print("\n[pytrends] Coleta concluída. Agora rode: python trends_csv.py")


if __name__ == "__main__":
    main()
