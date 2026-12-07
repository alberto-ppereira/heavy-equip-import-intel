#!/usr/bin/env bash
# Pipeline completo: câmbio -> importações -> SQL (staging, marts, qualidade).
# Uso: ./run_pipeline.sh
set -euo pipefail
cd "$(dirname "$0")"
source .venv/bin/activate
cd ingestion
python sgs.py --start 2015
python comex_csv.py --start 2015
python run_sql.py
