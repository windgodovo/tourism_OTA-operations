#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT_DIR="$ROOT_DIR/output"
TARGET_DIRS=()

if [[ -d "$ROOT_DIR/PPT" ]]; then
  TARGET_DIRS+=("$ROOT_DIR/PPT")
fi

if [[ -d "$ROOT_DIR/ppt" ]]; then
  TARGET_DIRS+=("$ROOT_DIR/ppt")
fi

if ! command -v npx >/dev/null 2>&1; then
  echo "Error: npx is required. Please install Node.js first."
  exit 1
fi

export_files_from_dir() {
  local dir="$1"
  local count=0

  if [[ ! -d "$dir" ]]; then
    return 0
  fi

  shopt -s nullglob
  local files=("$dir"/*.md)
  shopt -u nullglob

  if [[ ${#files[@]} -eq 0 ]]; then
    return 0
  fi

  echo "Exporting Markdown files in: $dir"

  for md in "${files[@]}"; do
    local name="$(basename "${md%.md}")"

    if [[ -n "$EXPORTED_NAMES" ]] && printf '%s\n' "$EXPORTED_NAMES" | grep -Fxq "$name"; then
      echo "  -> $name.md (skipped duplicate name)"
      continue
    fi

    local pdf="$OUTPUT_DIR/$name.pdf"
    echo "  -> $(basename "$md")"
    npx --yes @marp-team/marp-cli "$md" --pdf --allow-local-files --output "$pdf"
    EXPORTED_NAMES="${EXPORTED_NAMES}"$'\n'"$name"
    count=$((count + 1))
  done

  echo "Done: $count file(s) exported from $dir"
}

mkdir -p "$OUTPUT_DIR"

if [[ ${#TARGET_DIRS[@]} -eq 0 ]]; then
  echo "Error: no PPT markdown directory found."
  exit 1
fi

EXPORTED_NAMES=""

for target in "${TARGET_DIRS[@]}"; do
  export_files_from_dir "$target"
done

echo "All exports completed in: $OUTPUT_DIR"
