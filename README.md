# Heavy Equipment Import Intelligence

> Projeto de portfólio com dados públicos. Não representa dados de nenhuma empresa.
>
> English version: [README.en.md](README.en.md)

**Painel no Looker Studio:** [https://datastudio.google.com/reporting/20c0a60f-a424-4ab8-8540-63810f7103c0](https://datastudio.google.com/reporting/20c0a60f-a424-4ab8-8540-63810f7103c0) (páginas Marketing e Mercado)

![Página de Marketing: quando e onde investir em mídia](dashboard/monitor-importacoes-marketing_busca-interesse.png)

Pipeline automatizado que consolida as importações brasileiras de **empilhadeiras e paleteiras (SH 8427)** e **máquinas de terraplenagem (SH 8429)** no BigQuery, cruza com o câmbio do Banco Central e alimenta um painel no Looker Studio.

## Pergunta de negócio
Para uma importadora de máquinas e equipamentos: como evoluem o volume, o preço médio e o custo de entrada dessas importações, por país de origem, estado e porta de entrada? Onde está o risco de concentração?

## Principais achados (2015 a out/2026)
1. **Mercado em forte expansão.** O FOB importado de empilhadeiras e paleteiras cresceu 4,6 vezes entre 2015 e 2025 (US$ 164 mi para US$ 759 mi, 16,5% ao ano); o de terraplenagem, 3,1 vezes (US$ 282 mi para US$ 886 mi, 12,1% ao ano). De janeiro a outubro de 2026, os grupos cresceram 3,9% e 19,8% sobre o mesmo período de 2025.
2. **A China domina e puxou o preço médio para baixo.** Em empilhadeiras, a participação chinesa no FOB passou de 26% (2015) para 73% (2025) e 82% (jan-out/2026); o preço médio por kg caiu 30% (US$ 5,47 para 3,82). É efeito de mix: em 2025, o produto chinês custou US$ 3,21/kg, contra US$ 11,37/kg do alemão. Em terraplenagem, a liderança passou dos Estados Unidos (47% em 2015) para a China (62% em 2025), com queda de 36% no preço médio por kg.
3. **Concentração crescente de fornecedores.** O índice HHI por origem de empilhadeiras subiu de 1.719 (2015) para 5.490 (2025) e 6.815 (jan-out/2026): dependência cada vez maior de um único país de origem.
4. **Choque logístico de 2021-2022.** O frete por kg de empilhadeiras saiu de US$ 0,12 (2019) para US$ 0,49 (2022), cerca de 4 vezes, e a razão CIF/FOB chegou a 1,11; em 2023 voltou a US$ 0,20/kg e 1,05.
5. **Santa Catarina no centro.** SC foi a principal UF das importações de empilhadeiras em 2025 (44% do FOB). Itajaí foi a terceira maior porta de entrada dos dois grupos (US$ 301 mi), e Itajaí e São Francisco do Sul somaram US$ 413 mi.

![Página Mercado](dashboard/monitor-importacoes-base_mercado.png)

**Câmbio:** a correlação entre câmbio médio mensal e FOB mensal é 0,69, mas não deve ser lida como causal. As duas séries têm tendência de alta no período; uma análise correta usaria variações (por exemplo, ano contra ano), o que fica para a próxima versão.

## Frente de Marketing: quando e onde investir em mídia
Pergunta: para um importador que compra máquinas da China, em quais meses e em quais estados vale concentrar a verba de mídia? A análise cruza a demanda (interesse de busca no Google) com a oferta do mercado (importações vindas da China).

| Achado | Números |
|---|---|
| A busca fica acima da média de julho a outubro | Índice sazonal de busca (empilhadeira + paleteira) de 1,05 a 1,09 de julho a outubro; mínimo em dezembro (0,85) |
| O estoque chinês do mercado chega depois do pico de busca | Importações da China (SH 8427): setembro 1,19 e dezembro 1,28; terraplenagem (SH 8429): novembro 1,47, dezembro 1,36 e janeiro 1,15 |
| Há estados com muita busca e pouca importação direta | Empilhadeira: PR (interesse 84; 1,9% das importações da China em 2023-2025), GO, MT e MG; pá carregadeira: MT, RO, TO e MS, todos abaixo de 2% |
| A audiência cresce | Busca por "empilhadeira" +67% entre 2016 e 2025; "paleteira" 2,3 vezes; "pá carregadeira" 2,6 vezes |

Índice sazonal = valor do mês ÷ média mensal do mesmo ano, médio entre 2016 e 2025 (1,00 = mês típico). Dividir pelo próprio ano tira o efeito do crescimento do mercado. O Google Trends é um índice relativo (0 a 100), não volume de buscas: serve para comparar meses e estados.

## Fontes
| Fonte | Uso | Acesso |
|---|---|---|
| Comex Stat (MDIC), API `POST /general` | Rota principal: importações mensais por NCM, país, UF, via e URF; FOB, frete, seguro, CIF, kg e quantidade | API pública, sem chave, via n8n |
| MDIC, base de dados bruta do Comex Stat (`IMP_YYYY.csv`) | Rota de contingência e conciliação, com as mesmas variáveis | CSV oficial, um arquivo por ano, via Python |
| MDIC, `IMP_TOTAIS_CONFERENCIA.csv` | Totais oficiais por ano, usados na conciliação | CSV oficial |
| MDIC, tabelas auxiliares (NCM, país, via, URF, UF) | Nomes e descrições | CSV oficial |
| BCB SGS, série 1 | Dólar comercial (venda), diário | API pública (GET), sem chave |
| Google Trends | Interesse de busca por mês (2016 a 2026) e por estado (2021 a 2026): "empilhadeira", "paleteira", "retroescavadeira", "pá carregadeira" | Biblioteca pytrends-modern (não oficial); exportação manual como contingência |

Duas rotas independentes trazem os mesmos dados: a API do Comex Stat (n8n) alimenta o painel; os arquivos oficiais (Python) servem de contingência e de conciliação. Durante a construção, a API ficou em manutenção e o pipeline seguiu pela rota CSV.

## Arquitetura
```
Comex Stat API ──── n8n (seg 06h30, proteção contra carga parcial) ──> raw.comex_import_api ─┐ principal
MDIC CSV (~2 mi linhas/ano) ── Python (streaming + filtro) ──────────> raw.comex_import_raw ─┤ contingência
BCB SGS API ─────── n8n (seg 07h) ───────────────────────────────────> raw.fx_usd_sgs1 ──────┤
                                                                                            v
                         staging (escolhe a rota) ─> marts ─> Looker Studio
                                    └─> ops.quality_checks (conciliação API x CSV x totais oficiais)
n8n também: CALL ops.sp_refresh(), monitor de publicação do MDIC (HEAD, seg 06h),
            registro de execuções e erros em ops.pipeline_log
Google Trends ── n8n (dia 5, 08h) ─> serviço Python em contêiner (pytrends-modern) ──> raw.trends_time, raw.trends_uf ─> views de Marketing
              └─ contingência: exportação manual do CSV + trends_csv.py
```

**Decisões de arquitetura**
- **Duas rotas para a mesma fonte, com escolha automática.** O staging usa a API quando ela tem dados e cobre pelo menos o mesmo último mês que o CSV; caso contrário, usa o CSV. A coluna `fonte` registra a rota ativa. Nomes de país, UF e via vindos da API são convertidos para os códigos do MDIC pelas tabelas auxiliares, e uma checagem garante que nenhum fique sem código.
- **Proteção contra carga parcial (n8n).** Antes do load job, o fluxo confere se todos os anos responderam com dados e se o total não caiu mais de 10% em relação à tabela atual. Se algo falhar, a carga é cancelada, os dados anteriores ficam intactos e o erro vai para `ops.pipeline_log`. O load job com substituição da tabela é atômico.
- **Python para os arquivos grandes, n8n para orquestração.** Os CSVs anuais do MDIC têm cerca de 2 milhões de linhas cada; o Python lê em streaming, mantém só as NCMs do projeto e soma os totais do arquivo para a conciliação. O n8n integra a API do BCB, dispara as transformações no BigQuery, monitora a publicação de novos dados e registra cada execução.
- **BigQuery sandbox.** Sem DML e sem streaming, e com expiração de tabelas em 60 dias. Por isso: carga por *load jobs* que substituem a tabela (idempotente), camadas recriadas com `CREATE OR REPLACE`, log gravado por load job em modo append, e execução semanal, que mantém tudo dentro do prazo.
- **Particionamento e clusterização.** Partição por faixa de inteiros (`ano`) e cluster por NCM e país. A partição por inteiro evita a expiração de partições por data do sandbox.
- **Serviço em contêiner para o Google Trends.** O n8n não roda bibliotecas Python externas; por isso a coleta virou um serviço pequeno (`services/trends`) no mesmo docker compose do n8n, acessível só pela rede interna (`http://trends:8000`). O n8n chama `POST /atualizar`, valida a resposta e grava o log; se o Google bloquear, o serviço responde 503, os dados anteriores ficam intactos e o erro vai para `ops.pipeline_log`.
- **Custo.** Uma atualização completa processa cerca de 16 MB (staging 6,8 MB, marts 5,2 MB, qualidade 4,1 MB; as views de Marketing são lidas sob demanda).
- **Google Trends sem API aberta.** A API oficial está em alpha com acesso restrito; a coleta usa o pytrends-modern em modo HTTP (sem login), grava CSVs no mesmo formato da exportação manual e um único script (`trends_csv.py`) faz a carga, venha o arquivo de onde vier.
- **Certificado do MDIC.** O servidor `balanca.mdic.gov.br` não envia o certificado intermediário. Em vez de desligar a verificação TLS, `scripts/build_ca_bundle.sh` baixa o intermediário oficial (AC SERPRO, emitido pela GlobalSign) pelo endereço indicado no próprio certificado.

## Qualidade e conciliação
`sql/90_quality.sql` grava `ops.quality_checks` a cada execução:
- número de linhas e FOB total de cada arquivo anual contra os totais oficiais do MDIC (`IMP_TOTAIS_CONFERENCIA.csv`): diferença zero em todos os anos de 2015 a 2026;
- rota API contra rota CSV, por ano: linhas, FOB e CIF (o CIF informado pela API contra FOB + frete + seguro do CSV): diferença zero em todos os anos;
- rota ativa no staging e registros sem código de país, UF ou via;
- linhas carregadas contra linhas filtradas, chaves duplicadas, nulos em campos-chave, meses sem câmbio, países sem nome e defasagem do último mês disponível.

## Modelo de dados
- `staging.comex_import`: importações tipadas, com CIF calculado (FOB + frete + seguro).
- `staging.fx_monthly`: câmbio médio mensal.
- `marts.fct_import_monthly`: fato mensal por NCM, país, UF, via e URF, com câmbio e proxy de custo em R$.
- Dimensões: `dim_ncm_group`, `dim_country`, `dim_via`, `dim_urf`, `dim_uf`.
- Views para o painel: `vw_mercado_mensal` (YoY e média móvel de 12 meses), `vw_origem_anual` (participação e ranking), `vw_top5_origens` (QUALIFY), `vw_concentracao_anual` (HHI), `vw_uf_anual`, `vw_entrada_anual`.
- Views de Marketing (`sql/25_marketing.sql`): `vw_sazonalidade_importacao` (importações da China por mês), `vw_sazonalidade_busca` (busca por termo e mês), `vw_calendario_marketing` (as duas lado a lado) e `vw_busca_uf` (interesse por estado × participação nas importações da China, 2023 a 2025).
- `marts.dim_metric`: dicionário de métricas dentro do BigQuery. Detalhes em `docs/dicionario_dados.md`.

## Estrutura do repositório
```
ingestion/   Python: câmbio (sgs.py), importações via CSV (comex_csv.py), teste da API (comex_probe.py), Google Trends (trends_pytrends.py, trends_csv.py), SQL (run_sql.py), resumos (summary.py, summary_mkt.py)
data/trends/ CSVs do Google Trends (versionados)
n8n/         workflows exportados (JSON, sem credenciais)
services/    serviço de coleta do Google Trends (Dockerfile, app.py)
sql/         DDL, staging, marts e qualidade
scripts/     utilitários (cadeia de certificados do MDIC)
docs/        dicionário de dados
dashboard/   mockups e capturas do painel
```

## Como reproduzir
1. Crie um projeto no GCP e rode `sql/00_ddl.sql` no BigQuery.
2. Crie uma conta de serviço com os papéis *BigQuery Data Editor* e *BigQuery Job User* e gere uma chave JSON, guardada fora do repositório.
3. Copie `.env.example` para `.env` e preencha.
4. Python: `python -m venv .venv`, ative o ambiente e rode `pip install -r requirements.txt`.
5. Rode `bash scripts/build_ca_bundle.sh`.
6. Rode `bash run_pipeline.sh`, que executa o câmbio, as importações e o SQL, e cria a procedure `ops.sp_refresh`.
7. n8n: importe os JSON de `n8n/` (`wf_erros`, `wf_comex_api`, `wf_cambio_refresh`, `wf_monitor_mdic`, `wf_trends`), associe a credencial "Google Service Account API" (escopo `https://www.googleapis.com/auth/bigquery`) e defina "HEI - Registro de erros" como Error Workflow.
8. Google Trends: adicione o serviço `trends` ao docker compose do n8n (`build: services/trends`, montando a pasta do projeto e a da chave no mesmo caminho, só leitura) e rode `docker compose up -d --build`; o fluxo `wf_trends` dispara a coleta todo dia 5. Para rodar à mão: `python ingestion/trends_pytrends.py` e depois `python ingestion/trends_csv.py`. Se a coleta for bloqueada, exporte os CSVs em trends.google.com.br para `data/trends/` e rode só o `trends_csv.py`.

## Limitações
- Os dados do Comex Stat são agregados: não identificam empresas nem concorrentes.
- O projeto descreve importações do mercado nacional, não vendas de uma empresa.
- A UF pode representar o domicílio do importador, não necessariamente o destino físico da mercadoria.
- A proxy de custo de entrada em R$ (CIF × câmbio médio do mês) não inclui tributos de importação, taxas nem custos portuários.
- 2026 cobre janeiro a outubro.
- O Google Trends é um índice relativo; no mapa por estado ele mede a fatia das buscas do próprio estado, então estados pequenos podem ter índice alto com poucas buscas.
- Não há dados de plataformas de anúncios nem de rastreio de contêineres. As APIs de cronograma e rastreio dos armadores pesquisadas exigem relacionamento comercial, e os agregadores AIS são pagos.

## Próximos passos
- Previsão mensal de volume e preço com sazonalidade, validada por MAPE contra um baseline sazonal ingênuo.
- Análise do câmbio com variações em vez de níveis.
- Movimentação de contêineres nos portos de SC (ANTAQ).
- Migrar a coleta do Google Trends para a API oficial quando o acesso for liberado.
- Cruzar com dados internos de leads, vendas e investimento em mídia para medir o retorno por mês e por estado.
- Hospedar o n8n numa VM para que os agendamentos não dependam de um computador ligado.

## Fontes e atribuição
Dados: Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), base de dados bruta do Comex Stat; Banco Central do Brasil (SGS).
