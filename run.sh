#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
PYTHONPATH=etl python3 -m etl.load --data data --db planning.db
