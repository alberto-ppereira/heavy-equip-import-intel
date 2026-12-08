# Dicionário de dados

Resumo das métricas, dimensões e tabelas do projeto. A versão completa (tabelas, campos, métricas, checagens e linhagem) está em `dicionario_dados.xlsx`, e a versão consultável dentro do BigQuery, em `marts.dim_metric`.

## Métricas

| Métrica | Definição | Unidade | Observação |
|---|---|---|---|
| FOB | Valor da mercadoria embarcada, sem frete e seguro internacionais | US$ | |
| Frete | Valor do frete internacional | US$ | Só importação |
| Seguro | Valor do seguro internacional | US$ | Só importação |
| CIF | FOB + frete + seguro | US$ | Só importação |
| kg líquido | Peso líquido da mercadoria | kg | |
| Quantidade estatística | Quantidade na unidade estatística da NCM | unidade da NCM | Só em NCM de 8 dígitos |
| preco_medio_usd_kg | FOB ÷ kg líquido | US$/kg | |
| preco_medio_usd_unidade | FOB ÷ quantidade estatística | US$/unidade | Só em NCM de 8 dígitos |
| frete_usd_kg | Frete ÷ kg líquido | US$/kg | |
| custo_entrada_ratio | CIF ÷ FOB | razão | |
| participação da origem | FOB da origem ÷ FOB do grupo no período | % | |
| HHI | Soma dos quadrados das participações por origem | 0 a 10.000 | Concentração; maior = mais concentrado |
| YoY | Variação contra o mesmo mês do ano anterior | % | |
| CAGR | (valor final ÷ valor inicial)^(1/anos) − 1 | % a.a. | |
| câmbio médio mensal | Média simples das cotações diárias de venda no mês | R$/US$ | BCB SGS série 1 |
| índice sazonal (importação ou busca) | Valor do mês ÷ média mensal do mesmo ano, médio entre 2016 e 2025 | razão (1,00 = mês típico) | Remove o efeito do crescimento do mercado |
| interesse de busca | Índice relativo do Google Trends | 0 a 100 | Não é volume; por estado, mede a fatia das buscas do próprio estado |
| share_importacao_china | FOB importado da China pelo estado ÷ FOB importado da China pelos estados, 2023 a 2025 | % | Por grupo de produto |
| proxy de custo de entrada (R$) | CIF × câmbio médio do mês | R$ | Não inclui tributos, taxas nem custos portuários: não é o custo total de importação |

## Campos calculados no Looker Studio (página de Marketing)

| Campo | Fórmula | Unidade | Observação |
|---|---|---|---|
| share_china | `IFNULL(share_importacao_china, 0)` | % | Mostra 0% quando o estado não importa da China |
| score_midia | Busca ≥ 50 e importação < 5%: `75 + interesse × 0,24`; busca ≥ 50: `50 + interesse × 0,24`; importação < 5%: `25 + interesse × 0,24`; demais: `interesse × 0,24` (arredondado) | 0 a 100 | Patamares: 75–100 oportunidade de mídia, 50–74 mercado disputado, 25–49 baixa prioridade, 0–24 polo de distribuição. Dentro do patamar, quem busca mais fica à frente. Filtrar um único termo de busca |

Os cortes (interesse 50 e 5% das importações da China) são critério da análise e podem ser ajustados.

## Dimensões

| Campo | Definição | Observação |
|---|---|---|
| NCM | Nomenclatura Comum do Mercosul, 8 dígitos | Grupos do MVP: SH 8427 e 8429 |
| País | País de origem da mercadoria | |
| UF | Unidade da Federação | Pode representar o domicílio do importador, não necessariamente o destino físico da mercadoria |
| Via | Modal de transporte (marítima, aérea etc.) | |
| URF | Unidade da Receita Federal de despacho | |

## Tabelas

A lista completa de tabelas, campos, métricas, checagens e linhagem está em `dicionario_dados.xlsx`. Resumo:

| Tabela | Conteúdo | Carga |
|---|---|---|
| raw.comex_import_api | Importações mensais SH 8427/8429 (rota principal) | n8n, load job com substituição |
| raw.comex_import_raw | Importações mensais SH 8427/8429 (contingência) | Python, load job com substituição |
| raw.fx_usd_sgs1 | Câmbio diário | n8n ou Python, substituição |
| raw.trends_time, raw.trends_uf | Google Trends por mês e por estado | n8n (dia 5) chama o serviço `trends` em contêiner; `trends_csv.py` substitui as tabelas |
| staging.comex_import | Importações tipadas, com a rota ativa | `CALL ops.sp_refresh()` |
| marts.fct_import_monthly e vw_* | Fato mensal e views do painel | `CALL ops.sp_refresh()` |
| marts.vw_calendario_marketing, vw_busca_uf | Calendário e mapa da frente de Marketing | Views (`25_marketing.sql`) |
| ops.quality_checks, ops.pipeline_log | Qualidade e log de execuções | `sp_refresh()` e load jobs em append |
