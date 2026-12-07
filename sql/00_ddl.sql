-- =============================================================================
-- 00_ddl.sql
-- Propósito: criar datasets e as tabelas cujo esquema já está confirmado.
-- Entradas:  nenhuma.
-- Saídas:    datasets raw, staging, marts, ops; tabelas raw.fx_usd_sgs1 e
--            ops.pipeline_log.
-- Observação: no sandbox, toda tabela expira em 60 dias. O pipeline recria e
--            recarrega as tabelas semanalmente. As tabelas do Comex Stat serão
--            definidas depois de confirmar os campos reais da resposta da API.
-- =============================================================================

CREATE SCHEMA IF NOT EXISTS `heavy-equip-import-intel.raw`     OPTIONS (location = 'US');
CREATE SCHEMA IF NOT EXISTS `heavy-equip-import-intel.staging` OPTIONS (location = 'US');
CREATE SCHEMA IF NOT EXISTS `heavy-equip-import-intel.marts`   OPTIONS (location = 'US');
CREATE SCHEMA IF NOT EXISTS `heavy-equip-import-intel.ops`     OPTIONS (location = 'US');

-- Câmbio diário (BCB SGS série 1: dólar comercial, venda)
CREATE TABLE IF NOT EXISTS `heavy-equip-import-intel.raw.fx_usd_sgs1` (
  data_cotacao DATE      NOT NULL OPTIONS (description = 'Data da cotação'),
  valor        NUMERIC   NOT NULL OPTIONS (description = 'R$ por US$ (venda)'),
  loaded_at    TIMESTAMP NOT NULL OPTIONS (description = 'Momento da carga')
)
OPTIONS (description = 'BCB SGS série 1 - dólar comercial (venda), diário');

-- Log de execuções do pipeline
CREATE TABLE IF NOT EXISTS `heavy-equip-import-intel.ops.pipeline_log` (
  run_id      STRING    NOT NULL OPTIONS (description = 'Identificador da execução'),
  source      STRING    NOT NULL OPTIONS (description = 'comex | sgs'),
  period      STRING             OPTIONS (description = 'Período carregado, ex.: 2024'),
  rows_loaded INT64              OPTIONS (description = 'Linhas carregadas'),
  status      STRING    NOT NULL OPTIONS (description = 'success | error'),
  message     STRING             OPTIONS (description = 'Detalhe ou erro'),
  logged_at   TIMESTAMP NOT NULL OPTIONS (description = 'Momento do registro')
)
OPTIONS (description = 'Log das execuções de carga (append via load job)');
