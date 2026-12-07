-- =============================================================================
-- 10_staging.sql
-- Propósito: tipar e unificar as importações, escolhendo a rota de ingestão.
-- Entradas:  raw.comex_import_api (API Comex Stat via n8n) - rota principal
--            raw.comex_import_raw (CSV oficial via Python)  - contingência
--            raw.aux_pais, raw.aux_uf, raw.aux_via (mapeiam nomes da API -> códigos)
--            raw.fx_usd_sgs1
-- Saídas:    staging.comex_import (partição por ano, cluster por NCM e país)
--            staging.fx_monthly
-- Regra de fonte: usa a API quando ela tem dados e cobre pelo menos o mesmo
--            último mês que o CSV; caso contrário, usa o CSV. A coluna `fonte`
--            registra qual rota alimentou o painel.
-- Sandbox:   sem DML; tabelas recriadas a cada execução (CREATE OR REPLACE).
-- =============================================================================

CREATE TABLE IF NOT EXISTS `heavy-equip-import-intel.raw.comex_import_api` (
  ano INT64 NOT NULL, mes INT64 NOT NULL, co_ncm STRING NOT NULL, ncm_desc STRING,
  pais STRING, uf_nome STRING, via STRING, urf_cod STRING, urf STRING,
  vl_fob NUMERIC, vl_frete NUMERIC, vl_seguro NUMERIC, vl_cif NUMERIC,
  kg_liquido NUMERIC, qt_estat NUMERIC, loaded_at TIMESTAMP NOT NULL
)
PARTITION BY RANGE_BUCKET(ano, GENERATE_ARRAY(2015, 2032, 1))
CLUSTER BY co_ncm, pais;

CREATE OR REPLACE TABLE `heavy-equip-import-intel.staging.comex_import`
PARTITION BY RANGE_BUCKET(ano, GENERATE_ARRAY(2015, 2032, 1))
CLUSTER BY co_ncm, pais_cod
OPTIONS (description = 'Importações SH 8427/8429 tipadas; rota API (principal) ou CSV (contingência)')
AS
WITH
-- Chaves de texto normalizadas (sem acento, maiúsculas) para casar nomes da API com as tabelas do MDIC
pais_map AS (
  SELECT UPPER(REGEXP_REPLACE(NORMALIZE(TRIM(no_pais), NFD), r'\pM', '')) AS k,
         MIN(SAFE_CAST(co_pais AS INT64)) AS pais_cod
  FROM `heavy-equip-import-intel.raw.aux_pais` GROUP BY k
),
uf_map AS (
  SELECT UPPER(REGEXP_REPLACE(NORMALIZE(TRIM(no_uf), NFD), r'\pM', '')) AS k, MIN(sg_uf) AS uf
  FROM `heavy-equip-import-intel.raw.aux_uf` GROUP BY k
),
via_map AS (
  SELECT UPPER(REGEXP_REPLACE(NORMALIZE(TRIM(no_via), NFD), r'\pM', '')) AS k,
         MIN(SAFE_CAST(co_via AS INT64)) AS via_cod
  FROM `heavy-equip-import-intel.raw.aux_via` GROUP BY k
),
api AS (
  SELECT
    a.ano, a.mes, a.co_ncm, CAST(NULL AS STRING) AS co_unid,
    p.pais_cod, u.uf, v.via_cod, SAFE_CAST(a.urf_cod AS INT64) AS urf_cod,
    IFNULL(a.qt_estat, 0) AS qt_estat, IFNULL(a.kg_liquido, 0) AS kg_liquido,
    IFNULL(a.vl_fob, 0) AS vl_fob, IFNULL(a.vl_frete, 0) AS vl_frete,
    IFNULL(a.vl_seguro, 0) AS vl_seguro, IFNULL(a.vl_cif, 0) AS vl_cif,
    'api' AS fonte, 'Comex Stat API' AS source_file, a.loaded_at
  FROM `heavy-equip-import-intel.raw.comex_import_api` a
  LEFT JOIN pais_map p ON p.k = UPPER(REGEXP_REPLACE(NORMALIZE(TRIM(a.pais), NFD), r'\pM', ''))
  LEFT JOIN uf_map  u ON u.k = UPPER(REGEXP_REPLACE(NORMALIZE(TRIM(a.uf_nome), NFD), r'\pM', ''))
  LEFT JOIN via_map v ON v.k = UPPER(REGEXP_REPLACE(NORMALIZE(TRIM(a.via), NFD), r'\pM', ''))
),
csv AS (
  SELECT
    ano, mes, co_ncm, co_unid,
    SAFE_CAST(co_pais AS INT64) AS pais_cod, sg_uf_ncm AS uf,
    SAFE_CAST(co_via AS INT64) AS via_cod, SAFE_CAST(co_urf AS INT64) AS urf_cod,
    IFNULL(qt_estat, 0) AS qt_estat, IFNULL(kg_liquido, 0) AS kg_liquido,
    IFNULL(vl_fob, 0) AS vl_fob, IFNULL(vl_frete, 0) AS vl_frete, IFNULL(vl_seguro, 0) AS vl_seguro,
    IFNULL(vl_fob, 0) + IFNULL(vl_frete, 0) + IFNULL(vl_seguro, 0) AS vl_cif,
    'csv' AS fonte, source_file, loaded_at
  FROM `heavy-equip-import-intel.raw.comex_import_raw`
),
escolha AS (
  SELECT IF(
    (SELECT COUNT(*) FROM api) > 0
    AND (SELECT MAX(DATE(ano, mes, 1)) FROM api) >= (SELECT MAX(DATE(ano, mes, 1)) FROM csv),
    'api', 'csv') AS fonte
),
unificado AS (
  SELECT * FROM api WHERE (SELECT fonte FROM escolha) = 'api'
  UNION ALL
  SELECT * FROM csv WHERE (SELECT fonte FROM escolha) = 'csv'
)
SELECT
  ano, mes, DATE(ano, mes, 1) AS periodo, co_ncm, SUBSTR(co_ncm, 1, 4) AS sh4,
  CASE SUBSTR(co_ncm, 1, 4)
    WHEN '8427' THEN 'Empilhadeiras e paleteiras (SH 8427)'
    WHEN '8429' THEN 'Terraplenagem (SH 8429)'
  END AS grupo,
  co_unid, pais_cod, uf, via_cod, urf_cod,
  qt_estat, kg_liquido, vl_fob, vl_frete, vl_seguro, vl_cif,
  fonte, source_file, loaded_at
FROM unificado;

CREATE OR REPLACE TABLE `heavy-equip-import-intel.staging.fx_monthly`
OPTIONS (description = 'Câmbio médio mensal (média simples das cotações diárias de venda, BCB SGS 1)')
AS
SELECT
  DATE_TRUNC(data_cotacao, MONTH) AS periodo,
  AVG(valor)                      AS fx_medio,
  COUNT(*)                        AS dias_cotados
FROM `heavy-equip-import-intel.raw.fx_usd_sgs1`
GROUP BY periodo;
