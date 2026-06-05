#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

SOURCE_DIR="${1:-$ROOT_DIR/excel}"
OUTPUT_DIR="${2:-$ROOT_DIR/output}"

python3 "$ROOT_DIR/python/daily_weekly_report_pipeline.py" \
  --source-dir "$SOURCE_DIR" \
  --output-dir "$OUTPUT_DIR"

echo "Done. Reports are in: $OUTPUT_DIR"
