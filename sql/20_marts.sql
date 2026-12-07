-- =============================================================================
-- 20_marts.sql
-- Propósito: dimensões, fato mensal e views analíticas que alimentam o painel.
-- Entradas:  staging.comex_import, staging.fx_monthly, raw.aux_* (tabelas MDIC)
-- Saídas:    marts.dim_ncm_group, dim_country, dim_via, dim_urf, dim_uf,
--            marts.fct_import_monthly, marts.dim_metric e as views vw_*
-- Sandbox:   tudo é recriado a cada execução (CREATE OR REPLACE).
-- =============================================================================

-- ---------------------------------------------------------------- Dimensões
CREATE OR REPLACE TABLE `heavy-equip-import-intel.marts.dim_ncm_group` AS
SELECT DISTINCT
  s.co_ncm,
  s.sh4,
  s.grupo,
  n.no_ncm_por AS descricao_ncm
FROM `heavy-equip-import-intel.staging.comex_import` s
LEFT JOIN `heavy-equip-import-intel.raw.aux_ncm` n
  ON LPAD(n.co_ncm, 8, '0') = s.co_ncm;

CREATE OR REPLACE TABLE `heavy-equip-import-intel.marts.dim_country` AS
SELECT SAFE_CAST(co_pais AS INT64) AS pais_cod, no_pais AS pais
FROM `heavy-equip-import-intel.raw.aux_pais`;

CREATE OR REPLACE TABLE `heavy-equip-import-intel.marts.dim_via` AS
SELECT SAFE_CAST(co_via AS INT64) AS via_cod, no_via AS via
FROM `heavy-equip-import-intel.raw.aux_via`;

CREATE OR REPLACE TABLE `heavy-equip-import-intel.marts.dim_urf` AS
SELECT SAFE_CAST(co_urf AS INT64) AS urf_cod, no_urf AS urf
FROM `heavy-equip-import-intel.raw.aux_urf`;

CREATE OR REPLACE TABLE `heavy-equip-import-intel.marts.dim_uf` AS
SELECT sg_uf AS uf, no_uf AS uf_nome, no_regiao AS regiao
FROM `heavy-equip-import-intel.raw.aux_uf`;

-- ---------------------------------------------------------------- Fato mensal
CREATE OR REPLACE TABLE `heavy-equip-import-intel.marts.fct_import_monthly`
PARTITION BY RANGE_BUCKET(ano, GENERATE_ARRAY(2015, 2032, 1))
CLUSTER BY co_ncm, pais_cod
OPTIONS (description = 'Importações mensais SH 8427/8429 por NCM, país, UF, via e URF, com câmbio do mês')
AS
SELECT
  s.periodo, s.ano, s.mes, s.co_ncm, s.sh4, s.grupo,
  s.pais_cod, s.uf, s.via_cod, s.urf_cod, s.fonte,
  SUM(s.qt_estat)   AS qt_estat,
  SUM(s.kg_liquido) AS kg_liquido,
  SUM(s.vl_fob)     AS vl_fob,
  SUM(s.vl_frete)   AS vl_frete,
  SUM(s.vl_seguro)  AS vl_seguro,
  SUM(s.vl_cif)     AS vl_cif,
  ANY_VALUE(f.fx_medio)                     AS fx_medio,
  SUM(s.vl_cif) * ANY_VALUE(f.fx_medio)     AS cif_brl_proxy
FROM `heavy-equip-import-intel.staging.comex_import` s
LEFT JOIN `heavy-equip-import-intel.staging.fx_monthly` f USING (periodo)
GROUP BY s.periodo, s.ano, s.mes, s.co_ncm, s.sh4, s.grupo,
         s.pais_cod, s.uf, s.via_cod, s.urf_cod, s.fonte;

-- ---------------------------------------------------------------- Views
-- Mercado mensal por grupo: volume, preço, custo de entrada, YoY e média móvel 12m
CREATE OR REPLACE VIEW `heavy-equip-import-intel.marts.vw_mercado_mensal` AS
WITH m AS (
  SELECT periodo, grupo,
         SUM(vl_fob) AS vl_fob, SUM(vl_cif) AS vl_cif, SUM(vl_frete) AS vl_frete,
         SUM(kg_liquido) AS kg_liquido, SUM(cif_brl_proxy) AS cif_brl_proxy,
         ANY_VALUE(fx_medio) AS fx_medio, ANY_VALUE(fonte) AS fonte
  FROM `heavy-equip-import-intel.marts.fct_import_monthly`
  GROUP BY periodo, grupo
)
SELECT
  m.*,
  SAFE_DIVIDE(m.vl_fob, m.kg_liquido)                 AS preco_usd_kg,
  SAFE_DIVIDE(m.vl_frete, m.kg_liquido)               AS frete_usd_kg,
  SAFE_DIVIDE(m.vl_cif, m.vl_fob)                     AS custo_entrada_ratio,
  SAFE_DIVIDE(m.vl_fob, p.vl_fob) - 1                 AS yoy_fob,
  SAFE_DIVIDE(m.kg_liquido, p.kg_liquido) - 1         AS yoy_kg,
  AVG(m.vl_fob) OVER (PARTITION BY m.grupo ORDER BY m.periodo
                      ROWS BETWEEN 11 PRECEDING AND CURRENT ROW) AS fob_mm12
FROM m
LEFT JOIN m AS p
  ON p.grupo = m.grupo AND p.periodo = DATE_SUB(m.periodo, INTERVAL 12 MONTH);

-- Origens por ano e grupo: participação, ranking e preço médio
CREATE OR REPLACE VIEW `heavy-equip-import-intel.marts.vw_origem_anual` AS
WITH a AS (
  SELECT ano, grupo, pais_cod,
         SUM(vl_fob) AS vl_fob, SUM(kg_liquido) AS kg_liquido, SUM(qt_estat) AS qt_estat
  FROM `heavy-equip-import-intel.marts.fct_import_monthly`
  GROUP BY ano, grupo, pais_cod
)
SELECT
  a.*,
  IFNULL(d.pais, CONCAT('Código ', CAST(a.pais_cod AS STRING))) AS pais,
  SAFE_DIVIDE(a.vl_fob, SUM(a.vl_fob) OVER (PARTITION BY a.ano, a.grupo)) AS share_fob,
  RANK() OVER (PARTITION BY a.ano, a.grupo ORDER BY a.vl_fob DESC)        AS rank_origem,
  SAFE_DIVIDE(a.vl_fob, a.kg_liquido)                                     AS preco_usd_kg
FROM a
LEFT JOIN `heavy-equip-import-intel.marts.dim_country` d USING (pais_cod);

-- Top 5 origens por ano e grupo (QUALIFY)
CREATE OR REPLACE VIEW `heavy-equip-import-intel.marts.vw_top5_origens` AS
SELECT ano, grupo, pais, vl_fob, share_fob, preco_usd_kg, rank_origem
FROM `heavy-equip-import-intel.marts.vw_origem_anual`
WHERE TRUE
QUALIFY ROW_NUMBER() OVER (PARTITION BY ano, grupo ORDER BY vl_fob DESC) <= 5;

-- Concentração por origem (HHI, escala 0 a 10.000)
CREATE OR REPLACE VIEW `heavy-equip-import-intel.marts.vw_concentracao_anual` AS
SELECT
  ano, grupo,
  SUM(POW(CAST(share_fob AS FLOAT64) * 100, 2))        AS hhi,
  COUNT(*)                                             AS n_origens,
  MAX(IF(rank_origem = 1, pais, NULL))                 AS principal_origem,
  MAX(IF(rank_origem = 1, share_fob, NULL))            AS share_principal
FROM `heavy-equip-import-intel.marts.vw_origem_anual`
GROUP BY ano, grupo;

-- Destino por UF
CREATE OR REPLACE VIEW `heavy-equip-import-intel.marts.vw_uf_anual` AS
WITH a AS (
  SELECT ano, grupo, uf, SUM(vl_fob) AS vl_fob, SUM(kg_liquido) AS kg_liquido
  FROM `heavy-equip-import-intel.marts.fct_import_monthly`
  GROUP BY ano, grupo, uf
)
SELECT a.*, u.uf_nome, u.regiao,
       SAFE_DIVIDE(a.vl_fob, SUM(a.vl_fob) OVER (PARTITION BY a.ano, a.grupo)) AS share_fob
FROM a
LEFT JOIN `heavy-equip-import-intel.marts.dim_uf` u USING (uf);

-- Entrada: via e URF (logística) com custo de entrada
CREATE OR REPLACE VIEW `heavy-equip-import-intel.marts.vw_entrada_anual` AS
WITH a AS (
  SELECT ano, grupo, via_cod, urf_cod,
         SUM(vl_fob) AS vl_fob, SUM(vl_cif) AS vl_cif, SUM(vl_frete) AS vl_frete,
         SUM(kg_liquido) AS kg_liquido
  FROM `heavy-equip-import-intel.marts.fct_import_monthly`
  GROUP BY ano, grupo, via_cod, urf_cod
)
SELECT a.*, v.via, r.urf,
       SAFE_DIVIDE(a.vl_fob, SUM(a.vl_fob) OVER (PARTITION BY a.ano, a.grupo)) AS share_fob,
       SAFE_DIVIDE(a.vl_cif, a.vl_fob)       AS custo_entrada_ratio,
       SAFE_DIVIDE(a.vl_frete, a.kg_liquido) AS frete_usd_kg
FROM a
LEFT JOIN `heavy-equip-import-intel.marts.dim_via` v USING (via_cod)
LEFT JOIN `heavy-equip-import-intel.marts.dim_urf` r USING (urf_cod);

-- ---------------------------------------------------------------- Dicionário no BigQuery
CREATE OR REPLACE TABLE `heavy-equip-import-intel.marts.dim_metric` AS
SELECT * FROM UNNEST([
  STRUCT('vl_fob' AS metrica, 'Valor da mercadoria embarcada, sem frete e seguro internacionais' AS definicao, 'US$' AS unidade, 'MDIC' AS fonte),
  ('vl_frete', 'Frete internacional', 'US$', 'MDIC'),
  ('vl_seguro', 'Seguro internacional', 'US$', 'MDIC'),
  ('vl_cif', 'FOB + frete + seguro', 'US$', 'Calculado'),
  ('kg_liquido', 'Peso líquido', 'kg', 'MDIC'),
  ('qt_estat', 'Quantidade na unidade estatística da NCM', 'unidade da NCM', 'MDIC'),
  ('preco_usd_kg', 'FOB / kg líquido', 'US$/kg', 'Calculado'),
  ('frete_usd_kg', 'Frete / kg líquido', 'US$/kg', 'Calculado'),
  ('custo_entrada_ratio', 'CIF / FOB', 'razão', 'Calculado'),
  ('share_fob', 'FOB do recorte / FOB do grupo no ano', '%', 'Calculado'),
  ('hhi', 'Soma dos quadrados das participações por origem (0 a 10.000)', 'índice', 'Calculado'),
  ('yoy_fob', 'Variação do FOB contra o mesmo mês do ano anterior', '%', 'Calculado'),
  ('fob_mm12', 'Média móvel de 12 meses do FOB mensal', 'US$', 'Calculado'),
  ('fx_medio', 'Média simples das cotações diárias de venda no mês', 'R$/US$', 'BCB SGS 1'),
  ('cif_brl_proxy', 'CIF x câmbio médio do mês; exclui tributos, taxas e custos portuários', 'R$', 'Calculado')
]);
