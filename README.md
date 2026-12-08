# Heavy Equipment Import Intelligence

> Projeto de portfólio com dados públicos. Não representa dados de nenhuma empresa.
>
> English version: [README.en.md](README.en.md)

**Quando e onde um importador de máquinas da China deve investir em mídia?** O projeto cruza a demanda (interesse de busca no Google) com a oferta (importações brasileiras vindas da China) e responde com um calendário de campanha e um ranking de estados. Por trás do painel há um pipeline automatizado no BigQuery, orquestrado pelo n8n, com dados do Comex Stat, do Banco Central e do Google Trends.

**Painel:** [Looker Studio](https://datastudio.google.com/reporting/20c0a60f-a424-4ab8-8540-63810f7103c0) (páginas Marketing e Mercado) · **Stack:** BigQuery (SQL) · n8n · Python · Docker · Looker Studio

![Página de Marketing: quando e onde investir em mídia](dashboard/monitor-importacoes-marketing_busca-interesse.png)

## Resumo
| | |
|---|---|
| **Pergunta** | Em quais meses e em quais estados concentrar a verba de mídia de empilhadeiras e paleteiras (SH 8427) e de máquinas de terraplenagem (SH 8429, linha amarela) |
| **Quando** | A busca por empilhadeira e paleteira fica acima da média de julho a outubro, antes dos picos de importação da China (setembro e dezembro). Na linha amarela, as máquinas chinesas chegam concentradas de novembro a janeiro, então a mídia deve vir antes |
| **Onde** | Estados com muita busca e pouca importação direta da China: PR, GO, MT e MG (empilhadeira); MT, RO, TO, AC e MS (pá carregadeira) |
| **Dados** | Comex Stat (MDIC), API e arquivos oficiais; câmbio do Banco Central (SGS); Google Trends |
| **Automação** | O n8n carrega importações e câmbio toda semana e o Google Trends todo mês; transformações e checagens de qualidade rodam no BigQuery a cada carga |

## Frente de Marketing: quando e onde investir em mídia
Para um importador que compra da China e vende ao cliente final, a análise responde duas perguntas: em que meses a demanda aparece (busca no Google) e em que estados essa demanda é menos atendida por importadores locais.

**Quando: calendário de busca × importação**

| Achado | Números |
|---|---|
| A busca fica acima da média de julho a outubro | Índice sazonal de busca (empilhadeira + paleteira) de 1,05 a 1,09 de julho a outubro; mínimo em dezembro (0,85) |
| O estoque chinês do mercado chega depois do pico de busca | Importações da China (SH 8427): setembro 1,19 e dezembro 1,28; terraplenagem (SH 8429): novembro 1,47, dezembro 1,36 e janeiro 1,15 |
| A audiência cresce | Busca por "empilhadeira" +67% entre 2016 e 2025; "paleteira" 2,3 vezes; "pá carregadeira" 2,6 vezes |

Índice sazonal = valor do mês ÷ média mensal do mesmo ano, médio entre 2016 e 2025 (1,00 = mês típico; 1,20 = 20% acima da média do ano). Dividir pelo próprio ano tira o efeito do crescimento do mercado e deixa busca e importação na mesma escala.

**Onde: score de mídia por estado**

O interesse de busca do Google Trends (0 a 100) mostra onde o termo pesa mais nas pesquisas de cada estado. A participação do estado nas importações da China (2023 a 2025) indica a presença de importadores locais, ou seja, de concorrência. O score combina os dois em quatro patamares:

| Score | Classe | Critério | Leitura |
|---|---|---|---|
| 75–100 | Oportunidade de mídia | Interesse ≥ 50 e importação < 5% | Demanda ativa e pouca oferta local: prioridade da verba |
| 50–74 | Mercado disputado | Interesse ≥ 50 e importação ≥ 5% | Demanda ativa, com importadores locais |
| 25–49 | Baixa prioridade | Interesse < 50 e importação < 5% | Pouca demanda visível |
| 0–24 | Polo de distribuição | Interesse < 50 e importação ≥ 5% | A mercadoria entra por ali e é vendida em outros estados |

Dentro de cada patamar, somam-se até 24 pontos proporcionais ao interesse, então quem busca mais fica à frente. Para "pá carregadeira", os cinco primeiros são MT (99), RO (91), TO (89), AC (88) e MS (88), todos com menos de 2% das importações da China. Para "empilhadeira", o PR lidera com interesse 84 e 1,9% das importações. A fórmula está em [`docs/dicionario_dados.md`](docs/dicionario_dados.md).

## Contexto de mercado (2015 a out/2026)
1. **Mercado em forte expansão.** O FOB importado de empilhadeiras e paleteiras cresceu 4,6 vezes entre 2015 e 2025 (US$ 164 mi para US$ 759 mi, 16,5% ao ano); o de terraplenagem, 3,1 vezes (US$ 282 mi para US$ 886 mi, 12,1% ao ano). De janeiro a outubro de 2026, os grupos cresceram 3,9% e 19,8% sobre o mesmo período de 2025.
2. **A China domina e puxou o preço médio para baixo.** Em empilhadeiras, a participação chinesa no FOB passou de 26% (2015) para 73% (2025) e 82% (jan-out/2026); o preço médio por kg caiu 30% (US$ 5,47 para 3,82). É efeito de mix: em 2025, o produto chinês custou US$ 3,21/kg, contra US$ 11,37/kg do alemão. Em terraplenagem, a liderança passou dos Estados Unidos (47% em 2015) para a China (62% em 2025), com queda de 36% no preço médio por kg.
3. **Concentração crescente de fornecedores.** O índice HHI por origem de empilhadeiras subiu de 1.719 (2015) para 5.490 (2025) e 6.815 (jan-out/2026).
4. **Choque logístico de 2021-2022.** O frete por kg de empilhadeiras saiu de US$ 0,12 (2019) para US$ 0,49 (2022), cerca de 4 vezes, e a razão CIF/FOB chegou a 1,11; em 2023 voltou a US$ 0,20/kg e 1,05.
5. **Santa Catarina no centro.** SC foi a principal UF das importações de empilhadeiras em 2025 (44% do FOB). Itajaí foi a terceira maior porta de entrada dos dois grupos (US$ 301 mi), e Itajaí e São Francisco do Sul somaram US$ 413 mi.

![Página Mercado](dashboard/monitor-importacoes-base_mercado.png)

**Câmbio:** a correlação entre câmbio médio mensal e FOB mensal é 0,69, mas não deve ser lida como causal. As duas séries têm tendência de alta no período; uma análise correta usaria variações (por exemplo, ano contra ano), o que fica para a próxima versão.

## Fontes
| Fonte | Uso | Acesso |
|---|---|---|
| Comex Stat (MDIC), API `POST /general` | Rota principal: importações mensais por NCM, país, UF, via e URF; FOB, frete, seguro, CIF, kg e quantidade | API pública, sem chave, via n8n |
| MDIC, base de dados bruta do Comex Stat (`IMP_YYYY.csv`) | Rota de contingência e conciliação, com as mesmas variáveis | CSV oficial, um arquivo por ano, via Python |
| MDIC, `IMP_TOTAIS_CONFERENCIA.csv` | Totais oficiais por ano, usados na conciliação | CSV oficial |
| MDIC, tabelas auxiliares (NCM, país, via, URF, UF) | Nomes e descrições | CSV oficial |
| BCB SGS, série 1 | Dólar comercial (venda), diário | API pública (GET), sem chave |
| Google Trends | Interesse de busca por mês (2016 a 2026) e por estado (2021 a 2026): "empilhadeira", "paleteira", "retroescavadeira", "pá carregadeira" | Biblioteca pytrends-modern (não oficial), em serviço chamado pelo n8n; exportação manual como contingência |

Duas rotas independentes trazem os dados do Comex Stat: a API (n8n) alimenta o painel; os arquivos oficiais (Python) servem de contingência e de conciliação. Durante a construção, a API ficou em manutenção e o pipeline seguiu pela rota CSV.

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
- **Python para os arquivos grandes, n8n para orquestração.** Os CSVs anuais do MDIC têm cerca de 2 milhões de linhas cada; o Python lê em streaming, mantém só as NCMs do projeto e soma os totais do arquivo para a conciliação. O n8n integra as APIs, dispara as transformações no BigQuery, monitora a publicação de novos dados e registra cada execução.
- **Serviço em contêiner para o Google Trends.** O Google Trends não tem API aberta (a oficial está em alpha, com acesso restrito) e o n8n não roda bibliotecas Python externas. Por isso a coleta virou um serviço pequeno (`services/trends`) no mesmo docker compose do n8n, acessível só pela rede interna. O n8n chama `POST /atualizar`, valida a resposta e grava o log; se o Google bloquear, o serviço responde 503 e os dados anteriores ficam intactos. Os CSVs saem no mesmo formato da exportação manual, e um único script (`trends_csv.py`) faz a carga, venha o arquivo de onde vier.
- **BigQuery sandbox.** Sem DML e sem streaming, e com expiração de tabelas em 60 dias. Por isso: carga por *load jobs* que substituem a tabela (idempotente), camadas recriadas com `CREATE OR REPLACE`, log gravado por load job em modo append, e execução semanal, que mantém tudo dentro do prazo.
- **Particionamento e clusterização.** Partição por faixa de inteiros (`ano`) e cluster por NCM e país. A partição por inteiro evita a expiração de partições por data do sandbox.
- **Custo.** Uma atualização completa processa cerca de 16 MB (staging 6,8 MB, marts 5,2 MB, qualidade 4,1 MB; as views de Marketing são lidas sob demanda).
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
- Views de Marketing (`sql/25_marketing.sql`): `vw_sazonalidade_importacao` (importações da China por mês), `vw_sazonalidade_busca` (busca por termo e mês), `vw_calendario_marketing` (as duas lado a lado) e `vw_busca_uf` (interesse por estado × participação nas importações da China, 2023 a 2025).
- Views de mercado: `vw_mercado_mensal` (YoY e média móvel de 12 meses), `vw_origem_anual` (participação e ranking), `vw_top5_origens` (QUALIFY), `vw_concentracao_anual` (HHI), `vw_uf_anual`, `vw_entrada_anual`.
- `marts.dim_metric`: dicionário de métricas dentro do BigQuery. Tabelas, campos, métricas, checagens e linhagem em [`docs/dicionario_dados.xlsx`](docs/dicionario_dados.xlsx); resumo em [`docs/dicionario_dados.md`](docs/dicionario_dados.md).

## Estrutura do repositório
```
ingestion/   Python: câmbio (sgs.py), importações via CSV (comex_csv.py), teste da API (comex_probe.py), Google Trends (trends_pytrends.py, trends_csv.py), SQL (run_sql.py), resumos (summary.py, summary_mkt.py)
services/    serviço de coleta do Google Trends (Dockerfile, app.py)
n8n/         workflows exportados (JSON, sem credenciais)
sql/         DDL, staging, marts, Marketing e qualidade
data/trends/ CSVs do Google Trends (versionados)
scripts/     utilitários (cadeia de certificados do MDIC)
docs/        dicionário de dados (Markdown e Excel)
dashboard/   capturas e mockups do painel
```

## Como reproduzir
1. Crie um projeto no GCP e rode `sql/00_ddl.sql` no BigQuery.
2. Crie uma conta de serviço com os papéis *BigQuery Data Editor* e *BigQuery Job User* e gere uma chave JSON, guardada fora do repositório.
3. Copie `.env.example` para `.env` e preencha.
4. Python: `python -m venv .venv`, ative o ambiente e rode `pip install -r requirements.txt`.
5. Rode `bash scripts/build_ca_bundle.sh`.
6. Rode `bash run_pipeline.sh`, que executa o câmbio, as importações e o SQL, e cria a procedure `ops.sp_refresh`.
7. n8n: importe os JSON de `n8n/` (`wf_erros`, `wf_comex_api`, `wf_cambio_refresh`, `wf_monitor_mdic`, `wf_trends`), associe a credencial "Google Service Account API" (escopo `https://www.googleapis.com/auth/bigquery`) e defina "HEI - Registro de erros" como Error Workflow.
8. Google Trends: adicione o serviço `trends` ao docker compose do n8n (`build: services/trends`, montando a pasta do projeto e a da chave no mesmo caminho, só leitura) e rode `docker compose up -d --build`; o fluxo `wf_trends` dispara a coleta todo dia 5. Para rodar à mão: `pip install pytrends-modern`, `python ingestion/trends_pytrends.py` e depois `python ingestion/trends_csv.py`. Se a coleta for bloqueada, exporte os CSVs em trends.google.com.br para `data/trends/` e rode só o `trends_csv.py`.

## Limitações
- Os dados do Comex Stat são agregados: não identificam empresas nem concorrentes.
- A UF pode representar o domicílio do importador, não necessariamente o destino físico da mercadoria.
- O Google Trends é um índice relativo, não volume de buscas: no recorte por estado, mede o peso do termo nas pesquisas do próprio estado, então estados pequenos podem ter índice alto com poucas buscas.
- Os cortes do score (interesse 50 e 5% das importações da China) são critério da análise, não regra de mercado.
- A proxy de custo de entrada em R$ (CIF × câmbio médio do mês) não inclui tributos de importação, taxas nem custos portuários.
- 2026 cobre janeiro a outubro.
- Não há dados de plataformas de anúncios nem de rastreio de contêineres. As APIs de cronograma e rastreio dos armadores pesquisadas exigem relacionamento comercial, e os agregadores AIS são pagos.

## Próximos passos
- Ponderar o score pelo volume de buscas (Planejador de Palavras-chave do Google Ads), que exige acesso a uma conta de anúncios.
- Cruzar com dados internos de leads, vendas e investimento em mídia para medir o retorno por mês e por estado.
- Previsão mensal de volume e preço com sazonalidade, validada por MAPE contra um baseline sazonal ingênuo.
- Análise do câmbio com variações em vez de níveis.
- Movimentação de contêineres nos portos de SC (ANTAQ).
- Migrar a coleta do Google Trends para a API oficial quando o acesso for liberado.
- Hospedar o n8n numa VM para que os agendamentos não dependam de um computador ligado.

## Licença e atribuição
Código sob licença [MIT](LICENSE). Dados: Ministério do Desenvolvimento, Indústria, Comércio e Serviços (MDIC), base de dados bruta e API do Comex Stat; Banco Central do Brasil (SGS); Google Trends.
