-- =============================================================================
-- 25_marketing.sql
-- Propósito: insumos para Marketing de um importador que compra da China:
--            calendário (sazonalidade das importações chinesas x sazonalidade
--            da busca no Google) e mapa de interesse de busca por estado.
-- Entradas:  marts.fct_import_monthly, marts.dim_country, marts.dim_uf,
--            raw.trends_time, raw.trends_uf (CSV do Google Trends, carga manual)
-- Saídas:    marts.vw_sazonalidade_importacao, marts.vw_sazonalidade_busca,
--            marts.vw_calendario_marketing, marts.vw_busca_uf
-- Método:    índice sazonal = valor do mês / média mensal do mesmo ano, médio
--            entre 2016 e 2025 (anos completos). 1,00 = mês típico; 1,20 = 20%
--            acima da média do ano. Normalizar por ano remove o crescimento.
-- Termos:    empilhadeira, paleteira -> SH 8427; retroescavadeira,
--            pá carregadeira -> SH 8429.
-- =============================================================================

CREATE TABLE IF NOT EXISTS `heavy-equip-import-intel.raw.trends_time` (
  data DATE, termo STRING, interesse FLOAT64, arquivo STRING, loaded_at TIMESTAMP);
CREATE TABLE IF NOT EXISTS `heavy-equip-import-intel.raw.trends_uf` (
  uf_nome STRING, termo STRING, interesse FLOAT64, periodo_ref STRING, arquivo STRING, loaded_at TIMESTAMP);

-- Sazonalidade das importações da China, por grupo
CREATE OR REPLACE VIEW `heavy-equip-import-intel.marts.vw_sazonalidade_importacao` AS
WITH m AS (
  SELECT f.grupo, f.ano, f.mes, SUM(f.vl_fob) AS fob
  FROM `heavy-equip-import-intel.marts.fct_import_monthly` f
  JOIN `heavy-equip-import-intel.marts.dim_country` d USING (pais_cod)
  WHERE d.pais = 'China' AND f.ano BETWEEN 2016 AND 2025
  GROUP BY f.grupo, f.ano, f.mes
),
y AS (SELECT grupo, ano, SUM(fob) / 12 AS media_mensal FROM m GROUP BY grupo, ano)
SELECT
  m.grupo, m.mes,
  AVG(SAFE_DIVIDE(m.fob, y.media_mensal)) AS indice_importacao,
  COUNT(*) AS anos
FROM m JOIN y USING (grupo, ano)
GROUP BY m.grupo, m.mes;

-- Sazonalidade da busca no Google, por termo e grupo
CREATE OR REPLACE VIEW `heavy-equip-import-intel.marts.vw_sazonalidade_busca` AS
WITH t AS (
  SELECT termo, DATE_TRUNC(data, MONTH) AS mes_ref, AVG(interesse) AS v
  FROM `heavy-equip-import-intel.raw.trends_time`
  WHERE EXTRACT(YEAR FROM data) BETWEEN 2016 AND 2025
  GROUP BY termo, mes_ref
),
y AS (
  SELECT termo, EXTRACT(YEAR FROM mes_ref) AS ano, AVG(v) AS media
  FROM t GROUP BY termo, ano
)
SELECT
  t.termo,
  CASE WHEN t.termo IN ('empilhadeira', 'paleteira') THEN 'Empilhadeiras e paleteiras (SH 8427)'
       ELSE 'Terraplenagem (SH 8429)' END AS grupo,
  EXTRACT(MONTH FROM t.mes_ref) AS mes,
  AVG(SAFE_DIVIDE(t.v, y.media)) AS indice_busca,
  COUNT(*) AS anos
FROM t JOIN y ON y.termo = t.termo AND y.ano = EXTRACT(YEAR FROM t.mes_ref)
GROUP BY t.termo, grupo, mes;

-- Calendário: importação (China) x busca, por grupo e mês
CREATE OR REPLACE VIEW `heavy-equip-import-intel.marts.vw_calendario_marketing` AS
SELECT
  i.grupo, i.mes,
  ['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'][OFFSET(i.mes - 1)] AS mes_nome,
  i.indice_importacao,
  b.indice_busca
FROM `heavy-equip-import-intel.marts.vw_sazonalidade_importacao` i
LEFT JOIN (
  SELECT grupo, mes, AVG(indice_busca) AS indice_busca
  FROM `heavy-equip-import-intel.marts.vw_sazonalidade_busca`
  GROUP BY grupo, mes
) b USING (grupo, mes);

-- Interesse de busca por estado x participação do estado nas importações da China (2023-2025)
CREATE OR REPLACE VIEW `heavy-equip-import-intel.marts.vw_busca_uf` AS
WITH uf_map AS (
  SELECT UPPER(REGEXP_REPLACE(NORMALIZE(TRIM(uf_nome), NFD), r'\pM', '')) AS k,
         ANY_VALUE(uf) AS uf, ANY_VALUE(uf_nome) AS uf_nome, ANY_VALUE(regiao) AS regiao
  FROM `heavy-equip-import-intel.marts.dim_uf` GROUP BY k
),
busca AS (
  SELECT
    u.uf, u.uf_nome, u.regiao, t.termo,
    CASE WHEN t.termo IN ('empilhadeira', 'paleteira') THEN 'Empilhadeiras e paleteiras (SH 8427)'
         ELSE 'Terraplenagem (SH 8429)' END AS grupo,
    t.interesse
  FROM `heavy-equip-import-intel.raw.trends_uf` t
  LEFT JOIN uf_map u ON u.k = UPPER(REGEXP_REPLACE(NORMALIZE(TRIM(t.uf_nome), NFD), r'\pM', ''))
),
imp AS (
  SELECT f.grupo, f.uf, SUM(f.vl_fob) AS fob
  FROM `heavy-equip-import-intel.marts.fct_import_monthly` f
  JOIN `heavy-equip-import-intel.marts.dim_country` d USING (pais_cod)
  WHERE d.pais = 'China' AND f.ano BETWEEN 2023 AND 2025
  GROUP BY f.grupo, f.uf
)
SELECT
  b.*,
  SAFE_DIVIDE(i.fob, SUM(i.fob) OVER (PARTITION BY b.grupo, b.termo)) AS share_importacao_china
FROM busca b
LEFT JOIN imp i ON i.grupo = b.grupo AND i.uf = b.uf;
