# Heavy Equipment Import Intelligence

> Portfolio project built on public data. It does not represent any company's data.

**Status:** work in progress (MVP). This is a draft; findings and figures will be added only after they are computed from the data.

## Business question
For an importer of machinery and equipment, how do the volume, average price and entry cost of Brazilian imports of forklifts and pallet trucks (HS 8427) and earthmoving machines (HS 8429) evolve by country of origin, state and customs unit of entry?

## Sources
| Source | Use | Access |
|---|---|---|
| Comex Stat (MDIC) | Monthly imports by NCM, country, state, transport mode and customs unit; FOB, freight, insurance, CIF, kg and quantity | Public API (POST), no key |
| BCB SGS, series 1 | USD/BRL exchange rate (sell), daily, aggregated monthly | Public API (GET), no key |

## Architecture
```
Comex Stat API ─┐
                ├─> n8n ─> BigQuery raw ─> staging ─> marts ─> Looker Studio
BCB SGS API ────┘              └─> ops.pipeline_log
```
- Datasets: `raw`, `staging`, `marts`, `ops`.
- Environment: BigQuery sandbox (no DML, no streaming; tables expire after 60 days).
  - Loads use load jobs that replace a whole year at a time (idempotent).
  - Staging and marts are rebuilt with `CREATE OR REPLACE`.
  - The pipeline runs weekly, which keeps every table inside the 60-day window.
  - Integer-range partitioning on `ano` (year) and clustering by NCM and country.

## Repository layout
```
ingestion/   Python extraction (API validation and future reuse)
n8n/         exported workflows (JSON, no credentials)
sql/         DDL, staging, marts and data-quality checks
docs/        data dictionary and diagram
dashboard/   dashboard link and screenshots
```

## How to reproduce
1. Create a GCP project and run `sql/00_ddl.sql` in BigQuery.
2. Create a service account with the *BigQuery Data Editor* and *BigQuery Job User* roles and generate a JSON key (kept outside the repository).
3. Copy `.env.example` to `.env` and fill it in.
4. Python: `python -m venv .venv`, activate it, then run `pip install -r requirements.txt`.
5. Exchange-rate load: `python ingestion/sgs.py --start 2015 --end 2025`.
6. n8n: import the JSON files in `n8n/` and attach a "Google Service Account API" credential (scope `https://www.googleapis.com/auth/bigquery`).

## Limitations
- Comex Stat data is aggregated: it does not identify companies or competitors.
- The project describes national market imports, not any company's sales.
- The entry-cost proxy (CIF × FX) excludes import duties, taxes and port costs.
- No ad-platform data and no container tracking: not reproducible with public data.
- The meaning of the state field for imports (destination or importer's domicile) is still to be confirmed in MDIC documentation.

## License and attribution
Data: Comex Stat/MDIC and Central Bank of Brazil (SGS).
