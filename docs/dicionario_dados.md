# Dicionário de dados

Rascunho. Será sincronizado com a tabela `marts.dim_metric` e completado conforme as métricas forem implementadas.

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
| proxy de custo de entrada (R$) | CIF × câmbio médio do mês | R$ | Não inclui tributos, taxas nem custos portuários: não é o custo total de importação |

## Dimensões

| Campo | Definição | Observação |
|---|---|---|
| NCM | Nomenclatura Comum do Mercosul, 8 dígitos | Grupos do MVP: SH 8427 e 8429 |
| País | País de origem da mercadoria | |
| UF | Unidade da Federação | Confirmar no MDIC se é destino ou domicílio do importador |
| Via | Modal de transporte (marítima, aérea etc.) | |
| URF | Unidade da Receita Federal de despacho | |

## Tabelas

| Tabela | Conteúdo | Carga |
|---|---|---|
| raw.fx_usd_sgs1 | Câmbio diário | Substituição total (load job) |
| ops.pipeline_log | Log de execuções | Append (load job) |
| raw.comex_import_raw | Importações mensais | A definir após confirmar a API |
