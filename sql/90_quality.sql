-- =============================================================================
-- 90_quality.sql
-- Propósito: checagens de qualidade gravadas em ops.quality_checks.
-- Entradas:  raw.comex_import_raw, ops.comex_file_totals, marts.fct_import_monthly,
--            staging.fx_monthly
-- Saídas:    ops.quality_checks (check, detalhe, valor, status)
-- Também compara a rota da API do Comex Stat (n8n -> raw.comex_import_api)
-- com a rota do CSV oficial (Python -> raw.comex_import_raw).
-- =============================================================================


CREATE OR REPLACE TABLE `heavy-equip-import-intel.ops.quality_checks` AS
WITH
linhas AS (  -- linhas carregadas x linhas filtradas no download, por ano
  SELECT t.ano, t.linhas_filtradas, COUNT(r.ano) AS linhas_raw
  FROM `heavy-equip-import-intel.ops.comex_file_totals` t
  LEFT JOIN `heavy-equip-import-intel.raw.comex_import_raw` r USING (ano)
  GROUP BY t.ano, t.linhas_filtradas
),
duplicadas AS (
  SELECT COUNT(*) AS n FROM (
    SELECT ano, mes, co_ncm, co_unid, co_pais, sg_uf_ncm, co_via, co_urf, COUNT(*) AS c
    FROM `heavy-equip-import-intel.raw.comex_import_raw`
    GROUP BY 1, 2, 3, 4, 5, 6, 7, 8
    HAVING c > 1
  )
),
nulos AS (
  SELECT COUNTIF(co_ncm IS NULL OR co_pais IS NULL OR vl_fob IS NULL) AS n
  FROM `heavy-equip-import-intel.raw.comex_import_raw`
),
sem_cambio AS (
  SELECT COUNT(DISTINCT periodo) AS n
  FROM `heavy-equip-import-intel.marts.fct_import_monthly`
  WHERE fx_medio IS NULL
),
conciliacao AS (  -- totais do arquivo inteiro x totais oficiais de conferência do MDIC
  SELECT
    t.ano,
    t.linhas,
    SAFE_CAST(c.numero_linhas AS INT64)                         AS linhas_oficial,
    t.vl_fob,
    SAFE_CAST(REPLACE(c.vl_fob, ',', '.') AS NUMERIC)           AS vl_fob_oficial
  FROM `heavy-equip-import-intel.ops.comex_file_totals` t
  LEFT JOIN `heavy-equip-import-intel.raw.aux_imp_totais_conferencia` c
    ON SAFE_CAST(c.co_ano AS INT64) = t.ano
),
api_csv AS (  -- mesma fonte por duas rotas: API (n8n) x CSV oficial (Python)
  SELECT c.ano, c.linhas_csv, c.fob_csv, c.cif_csv, a.linhas_api, a.fob_api, a.cif_api
  FROM (
    SELECT ano, COUNT(*) AS linhas_csv, SUM(vl_fob) AS fob_csv,
           SUM(IFNULL(vl_fob,0) + IFNULL(vl_frete,0) + IFNULL(vl_seguro,0)) AS cif_csv
    FROM `heavy-equip-import-intel.raw.comex_import_raw` GROUP BY ano
  ) c
  LEFT JOIN (
    SELECT ano, COUNT(*) AS linhas_api, SUM(vl_fob) AS fob_api, SUM(vl_cif) AS cif_api
    FROM `heavy-equip-import-intel.raw.comex_import_api` GROUP BY ano
  ) a USING (ano)
),
fonte_ativa AS (
  SELECT ANY_VALUE(fonte) AS fonte, COUNT(*) AS n,
         COUNTIF(pais_cod IS NULL OR uf IS NULL OR via_cod IS NULL) AS sem_codigo
  FROM `heavy-equip-import-intel.staging.comex_import`
),
sem_pais AS (
  SELECT COUNT(DISTINCT f.pais_cod) AS n
  FROM `heavy-equip-import-intel.marts.fct_import_monthly` f
  LEFT JOIN `heavy-equip-import-intel.marts.dim_country` d USING (pais_cod)
  WHERE d.pais IS NULL
)
SELECT 'linhas_por_ano' AS check_name, CAST(ano AS STRING) AS detalhe,
       linhas_raw AS valor,
       IF(linhas_raw = linhas_filtradas, 'OK', 'FALHA') AS status
FROM linhas
UNION ALL
SELECT 'conciliacao_linhas', CAST(ano AS STRING), linhas - linhas_oficial,
       IF(linhas = linhas_oficial, 'OK', 'FALHA')
FROM conciliacao
UNION ALL
SELECT 'conciliacao_fob_usd', CAST(ano AS STRING),
       CAST(ROUND(vl_fob - vl_fob_oficial) AS INT64),
       IF(ABS(vl_fob - vl_fob_oficial) < 1, 'OK', 'FALHA')
FROM conciliacao
UNION ALL
SELECT 'api_vs_csv_linhas', CAST(ano AS STRING), linhas_api - linhas_csv,
       CASE WHEN linhas_api IS NULL THEN 'SEM_DADOS' WHEN linhas_api = linhas_csv THEN 'OK' ELSE 'FALHA' END
FROM api_csv
UNION ALL
SELECT 'api_vs_csv_fob_usd', CAST(ano AS STRING), CAST(ROUND(fob_api - fob_csv) AS INT64),
       CASE WHEN fob_api IS NULL THEN 'SEM_DADOS' WHEN ABS(fob_api - fob_csv) < 1 THEN 'OK' ELSE 'FALHA' END
FROM api_csv
UNION ALL
SELECT 'api_vs_csv_cif_usd', CAST(ano AS STRING), CAST(ROUND(cif_api - cif_csv) AS INT64),
       CASE WHEN cif_api IS NULL THEN 'SEM_DADOS' WHEN ABS(cif_api - cif_csv) < 1 THEN 'OK' ELSE 'ATENCAO' END
FROM api_csv
UNION ALL
SELECT 'fonte_ativa_staging', fonte, n, IF(fonte = 'api', 'OK', 'ATENCAO') FROM fonte_ativa
UNION ALL
SELECT 'staging_sem_codigo', 'pais, uf ou via sem código', sem_codigo,
       IF(sem_codigo = 0, 'OK', 'ATENCAO') FROM fonte_ativa
UNION ALL
SELECT 'chaves_duplicadas', 'raw.comex_import_raw', n, IF(n = 0, 'OK', 'ATENCAO') FROM duplicadas
UNION ALL
SELECT 'nulos_em_campos_chave', 'co_ncm, co_pais, vl_fob', n, IF(n = 0, 'OK', 'FALHA') FROM nulos
UNION ALL
SELECT 'meses_sem_cambio', 'fct_import_monthly.fx_medio', n, IF(n = 0, 'OK', 'FALHA') FROM sem_cambio
UNION ALL
SELECT 'paises_sem_nome', 'dim_country', n, IF(n = 0, 'OK', 'ATENCAO') FROM sem_pais
UNION ALL
SELECT 'ultimo_mes_disponivel',
       CAST(MAX(periodo) AS STRING),
       DATE_DIFF(CURRENT_DATE(), MAX(periodo), MONTH),
       IF(DATE_DIFF(CURRENT_DATE(), MAX(periodo), MONTH) <= 3, 'OK', 'ATENCAO')
FROM `heavy-equip-import-intel.marts.fct_import_monthly`;
