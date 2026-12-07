# Heavy Equipment Import Intelligence

> Projeto de portfólio com dados públicos. Não representa dados de nenhuma empresa.

**Status:** em construção (MVP). Esta versão é um rascunho; achados e números serão incluídos somente depois de calculados a partir dos dados.

## Pergunta de negócio
Para uma importadora de máquinas e equipamentos, como evoluem o volume, o preço médio e o custo de entrada das importações brasileiras de empilhadeiras, paleteiras (SH 8427) e máquinas de terraplenagem (SH 8429), por país de origem, estado e unidade de entrada?

## Fontes
| Fonte | Uso | Acesso |
|---|---|---|
| Comex Stat (MDIC) | Importações mensais por NCM, país, UF, via e URF; FOB, frete, seguro, CIF, kg e quantidade | API pública (POST), sem chave |
| BCB SGS, série 1 | Dólar comercial (venda), diário, agregado por mês | API pública (GET), sem chave |

## Arquitetura
```
Comex Stat API ─┐
                ├─> n8n ─> BigQuery raw ─> staging ─> marts ─> Looker Studio
BCB SGS API ────┘              └─> ops.pipeline_log
```
- Datasets: `raw`, `staging`, `marts`, `ops`.
- Ambiente: BigQuery sandbox (sem DML e sem streaming; tabelas expiram em 60 dias).
  - Carga por *load jobs* com substituição do ano inteiro (idempotente).
  - Staging e marts recriados com `CREATE OR REPLACE`.
  - Pipeline semanal, o que mantém as tabelas sempre dentro do prazo de 60 dias.
  - Particionamento por faixa de inteiros (`ano`) e clusterização por NCM e país.

## Estrutura do repositório
```
ingestion/   extração em Python (validação das APIs e reuso futuro)
n8n/         workflows exportados (JSON, sem credenciais)
sql/         DDL, staging, marts e checagens de qualidade
docs/        dicionário de dados e diagrama
dashboard/   link e capturas do painel
```

## Como reproduzir
1. Crie um projeto no GCP e rode `sql/00_ddl.sql` no BigQuery.
2. Crie uma conta de serviço com os papéis *BigQuery Data Editor* e *BigQuery Job User* e gere uma chave JSON (fora do repositório).
3. Copie `.env.example` para `.env` e preencha.
4. Python: `python -m venv .venv`, ative o ambiente e rode `pip install -r requirements.txt`.
5. Carga do câmbio: `python ingestion/sgs.py --start 2015 --end 2025`.
6. n8n: importe os JSON de `n8n/` e associe a credencial "Google Service Account API" (escopo `https://www.googleapis.com/auth/bigquery`).

## Limitações
- Os dados do Comex Stat são agregados: não identificam empresas nem concorrentes.
- O projeto descreve importações do mercado nacional, não vendas de uma empresa.
- A proxy de custo de entrada (CIF × câmbio) não inclui tributos de importação nem custos portuários.
- Sem dados de plataformas de anúncios e sem rastreio de contêiner: não reproduzíveis com dados públicos.
- O significado do campo UF nas importações (destino ou domicílio do importador) ainda será confirmado na documentação do MDIC.

## Licença e atribuição
Dados: Comex Stat/MDIC e Banco Central do Brasil (SGS).
