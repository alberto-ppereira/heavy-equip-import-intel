# Heavy Equipment Import Intelligence

> Portfolio project built on public data. It does not represent any company's data.
>
> Versão em português: [README.md](README.md)

**Looker Studio dashboard:** [https://datastudio.google.com/reporting/20c0a60f-a424-4ab8-8540-63810f7103c0](https://datastudio.google.com/reporting/20c0a60f-a424-4ab8-8540-63810f7103c0) (Marketing and Market pages, in Portuguese)

![Marketing page: when and where to invest in media](dashboard/monitor-importacoes-marketing_busca-interesse.png)

Automated pipeline that consolidates Brazilian imports of **forklifts and pallet trucks (HS 8427)** and **earthmoving machinery (HS 8429)** in BigQuery, joins them with the Central Bank exchange rate, and feeds a Looker Studio dashboard.

## Business question
For an importer of machinery and equipment: how do volume, average price and landed cost of these imports evolve by country of origin, Brazilian state and port of entry? Where is the concentration risk?

## Key findings (2015 to Oct 2026)
1. **Strongly expanding market.** FOB imports of forklifts and pallet trucks grew 4.6x between 2015 and 2025 (US$ 164M to US$ 759M, 16.5% a year); earthmoving grew 3.1x (US$ 282M to US$ 886M, 12.1% a year). From January to October 2026, the groups grew 3.9% and 19.8% over the same period of 2025.
2. **China dominates and pulled the average price down.** In forklifts, China's share of FOB went from 26% (2015) to 73% (2025) and 82% (Jan-Oct 2026); the average price per kg fell 30% (US$ 5.47 to 3.82). This is a mix effect: in 2025, the Chinese product cost US$ 3.21/kg, against US$ 11.37/kg for the German one. In earthmoving, leadership moved from the United States (47% in 2015) to China (62% in 2025), with a 36% drop in average price per kg.
3. **Growing supplier concentration.** The HHI by origin for forklifts rose from 1,719 (2015) to 5,490 (2025) and 6,815 (Jan-Oct 2026): increasing dependence on a single country of origin.
4. **2021-2022 logistics shock.** Forklift freight per kg went from US$ 0.12 (2019) to US$ 0.49 (2022), about 4x, and the CIF/FOB ratio reached 1.11; in 2023 it returned to US$ 0.20/kg and 1.05.
5. **Santa Catarina at the center.** SC was the leading state for forklift imports in 2025 (44% of FOB). Itajaí was the third largest port of entry for both groups (US$ 301M), and Itajaí and São Francisco do Sul together reached US$ 413M.

![Market page](dashboard/monitor-importacoes-base_mercado.png)

**Exchange rate:** the correlation between the monthly average exchange rate and monthly FOB is 0.69, but it should not be read as causal. Both series trend upward over the period; a proper analysis would use changes (e.g. year over year), which is left for the next version.

## Marketing track: when and where to invest in media
Question: for an importer that buys machinery from China, in which months and in which states should the media budget be concentrated? The analysis crosses demand (Google search interest) with market supply (imports from China).

| Finding | Numbers |
|---|---|
| Search stays above average from July to October | Search seasonal index (forklift + pallet truck) of 1.05 to 1.09 from July to October; lowest in December (0.85) |
| Chinese stock reaches the market after the search peak | Imports from China (HS 8427): September 1.19 and December 1.28; earthmoving (HS 8429): November 1.47, December 1.36 and January 1.15 |
| Some states have high search and little direct import | Forklift: PR (interest 84; 1.9% of imports from China in 2023-2025), GO, MT and MG; wheel loader: MT, RO, TO and MS, all below 2% |
| The audience is growing | Searches for "empilhadeira" (forklift) +67% between 2016 and 2025; "paleteira" (pallet truck) 2.3x; "pá carregadeira" (wheel loader) 2.6x |

Seasonal index = month value ÷ monthly average of the same year, averaged over 2016 to 2025 (1.00 = typical month). Dividing by the year itself removes the market growth effect. Google Trends is a relative index (0 to 100), not search volume: it is meant for comparing months and states.

## Sources
| Source | Use | Access |
|---|---|---|
| Comex Stat (MDIC), API `POST /general` | Main route: monthly imports by NCM, country, state, transport mode and customs unit; FOB, freight, insurance, CIF, kg and quantity | Public API, no key, via n8n |
| MDIC, Comex Stat raw database (`IMP_YYYY.csv`) | Fallback and reconciliation route, with the same variables | Official CSV, one file per year, via Python |
| MDIC, `IMP_TOTAIS_CONFERENCIA.csv` | Official yearly totals, used for reconciliation | Official CSV |
| MDIC, lookup tables (NCM, country, mode, customs unit, state) | Names and descriptions | Official CSV |
| BCB SGS, series 1 | USD/BRL commercial rate (selling), daily | Public API (GET), no key |
| Google Trends | Search interest by month (2016 to 2026) and by state (2021 to 2026): "empilhadeira", "paleteira", "retroescavadeira", "pá carregadeira" | pytrends-modern library (unofficial); manual export as fallback |

Two independent routes bring the same data: the Comex Stat API (n8n) feeds the dashboard; the official files (Python) serve as fallback and for reconciliation. During the build, the API was under maintenance and the pipeline ran on the CSV route.

## Architecture
```
Comex Stat API ──── n8n (Mon 06:30, partial-load guard) ─────────────> raw.comex_import_api ─┐ main
MDIC CSV (~2M rows/year) ── Python (streaming + filter) ─────────────> raw.comex_import_raw ─┤ fallback
BCB SGS API ─────── n8n (Mon 07:00) ─────────────────────────────────> raw.fx_usd_sgs1 ──────┤
                                                                                            v
                         staging (picks the route) ─> marts ─> Looker Studio
                                    └─> ops.quality_checks (API x CSV x official totals)
n8n also: CALL ops.sp_refresh(), MDIC publication monitor (HEAD, Mon 06:00),
          run and error logging in ops.pipeline_log
Google Trends ── n8n (day 5, 08:00) ─> containerized Python service (pytrends-modern) ──> raw.trends_time, raw.trends_uf ─> Marketing views
              └─ fallback: manual CSV export + trends_csv.py
```

**Architecture decisions**
- **Two routes for the same source, chosen automatically.** Staging uses the API when it has data and covers at least the same latest month as the CSV; otherwise it uses the CSV. The `fonte` column records the active route. Country, state and mode names coming from the API are mapped to MDIC codes through the lookup tables, and a check ensures none is left without a code.
- **Partial-load guard (n8n).** Before the load job, the workflow checks that every year returned data and that the total did not drop more than 10% against the current table. If anything fails, the load is cancelled, the previous data stays intact and the error goes to `ops.pipeline_log`. The table-replacing load job is atomic.
- **Python for the large files, n8n for orchestration.** MDIC's yearly CSVs have about 2 million rows each; Python streams them, keeps only the project's NCMs and sums the file totals for reconciliation. n8n integrates the BCB API, triggers the BigQuery transformations, monitors new data releases and logs every run.
- **BigQuery sandbox.** No DML, no streaming, and 60-day table expiration. Hence: loads via table-replacing *load jobs* (idempotent), layers rebuilt with `CREATE OR REPLACE`, logs written by append load jobs, and a weekly run that keeps everything within the expiration window.
- **Partitioning and clustering.** Integer-range partitioning on `ano` (year) and clustering by NCM and country. Integer partitioning avoids the sandbox's date-partition expiration.
- **Containerized service for Google Trends.** n8n does not run external Python libraries, so collection became a small service (`services/trends`) in the same docker compose as n8n, reachable only on the internal network (`http://trends:8000`). n8n calls `POST /atualizar`, validates the response and writes the log; if Google blocks the request, the service returns 503, the previous data stays intact and the error goes to `ops.pipeline_log`.
- **Cost.** A full refresh processes about 16 MB (staging 6.8 MB, marts 5.2 MB, quality 4.1 MB; Marketing views are read on demand).
- **Google Trends has no open API.** The official API is in alpha with restricted access; collection uses pytrends-modern in HTTP mode (no login), writes CSVs in the same format as the manual export, and a single script (`trends_csv.py`) loads them regardless of where the file came from.
- **MDIC certificate.** The `balanca.mdic.gov.br` server does not send its intermediate certificate. Instead of disabling TLS verification, `scripts/build_ca_bundle.sh` downloads the official intermediate (AC SERPRO, issued by GlobalSign) from the address listed in the certificate itself.

## Quality and reconciliation
`sql/90_quality.sql` writes `ops.quality_checks` on every run:
- row count and total FOB of each yearly file against MDIC's official totals (`IMP_TOTAIS_CONFERENCIA.csv`): zero difference in every year from 2015 to 2026;
- API route against CSV route, by year: rows, FOB and CIF (CIF reported by the API against FOB + freight + insurance from the CSV): zero difference in every year;
- active route in staging and records without a country, state or mode code;
- loaded rows against filtered rows, duplicate keys, nulls in key fields, months without exchange rate, countries without a name, and lag of the latest available month.

## Data model
- `staging.comex_import`: typed imports, with calculated CIF (FOB + freight + insurance).
- `staging.fx_monthly`: monthly average exchange rate.
- `marts.fct_import_monthly`: monthly fact by NCM, country, state, mode and customs unit, with exchange rate and a BRL cost proxy.
- Dimensions: `dim_ncm_group`, `dim_country`, `dim_via`, `dim_urf`, `dim_uf`.
- Dashboard views: `vw_mercado_mensal` (YoY and 12-month moving average), `vw_origem_anual` (share and ranking), `vw_top5_origens` (QUALIFY), `vw_concentracao_anual` (HHI), `vw_uf_anual`, `vw_entrada_anual`.
- Marketing views (`sql/25_marketing.sql`): `vw_sazonalidade_importacao` (imports from China by month), `vw_sazonalidade_busca` (search by term and month), `vw_calendario_marketing` (both side by side) and `vw_busca_uf` (interest by state × share of imports from China, 2023 to 2025).
- `marts.dim_metric`: metric dictionary inside BigQuery. Details in `docs/dicionario_dados.md` (in Portuguese).

## Repository structure
```
ingestion/   Python: exchange rate (sgs.py), CSV imports (comex_csv.py), API test (comex_probe.py), Google Trends (trends_pytrends.py, trends_csv.py), SQL (run_sql.py), summaries (summary.py, summary_mkt.py)
data/trends/ Google Trends CSVs (versioned)
n8n/         exported workflows (JSON, no credentials)
services/    Google Trends collection service (Dockerfile, app.py)
sql/         DDL, staging, marts and quality
scripts/     utilities (MDIC certificate chain)
docs/        data dictionary
dashboard/   dashboard mockups and screenshots
```

## How to reproduce
1. Create a GCP project and run `sql/00_ddl.sql` in BigQuery.
2. Create a service account with the *BigQuery Data Editor* and *BigQuery Job User* roles and generate a JSON key, stored outside the repository.
3. Copy `.env.example` to `.env` and fill it in.
4. Python: `python -m venv .venv`, activate the environment and run `pip install -r requirements.txt`.
5. Run `bash scripts/build_ca_bundle.sh`.
6. Run `bash run_pipeline.sh`, which loads the exchange rate, the imports and the SQL, and creates the `ops.sp_refresh` procedure.
7. n8n: import the JSON files from `n8n/` (`wf_erros`, `wf_comex_api`, `wf_cambio_refresh`, `wf_monitor_mdic`, `wf_trends`), attach the "Google Service Account API" credential (scope `https://www.googleapis.com/auth/bigquery`) and set "HEI - Registro de erros" as the Error Workflow.
8. Google Trends: add the `trends` service to n8n's docker compose (`build: services/trends`, mounting the project folder and the key folder at the same paths, read-only) and run `docker compose up -d --build`; the `wf_trends` workflow triggers collection on day 5 of each month. To run it manually: `python ingestion/trends_pytrends.py` and then `python ingestion/trends_csv.py`. If collection is blocked, export the CSVs from trends.google.com.br into `data/trends/` and run only `trends_csv.py`.

## Limitations
- Comex Stat data is aggregated: it does not identify companies or competitors.
- The project describes national market imports, not one company's sales.
- The state may reflect the importer's registered address, not necessarily the goods' physical destination.
- The BRL landed-cost proxy (CIF × monthly average exchange rate) excludes import taxes, fees and port costs.
- 2026 covers January to October.
- Google Trends is a relative index; on the state map it measures the share of searches within each state, so small states can show a high index with few searches.
- There is no ad-platform or container-tracking data. The carrier schedule and tracking APIs researched require a commercial relationship, and AIS aggregators are paid.

## Next steps
- Monthly volume and price forecast with seasonality, validated by MAPE against a naive seasonal baseline.
- Exchange-rate analysis using changes instead of levels.
- Container movements at SC ports (ANTAQ).
- Move Google Trends collection to the official API once access is granted.
- Cross with internal lead, sales and media-spend data to measure return by month and by state.
- Host n8n on a VM so schedules don't depend on a computer being on.

## Sources and attribution
Data: Brazilian Ministry of Development, Industry, Trade and Services (MDIC), Comex Stat raw database; Central Bank of Brazil (SGS).
