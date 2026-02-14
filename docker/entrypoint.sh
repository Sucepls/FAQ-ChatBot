#!/usr/bin/env sh
set -eu

INDEX_FILE="${VECTOR_DIR:-data/vectorstore}/index.faiss"
BUILD_INDEX_ON_START="${BUILD_INDEX_ON_START:-false}"

if [ "$BUILD_INDEX_ON_START" = "true" ] && [ ! -f "$INDEX_FILE" ]; then
  echo "[entrypoint] Vector index not found at $INDEX_FILE. Building index..."
  python -m src.ingest
else
  echo "[entrypoint] Skipping ingest (BUILD_INDEX_ON_START=$BUILD_INDEX_ON_START, index_exists=$( [ -f "$INDEX_FILE" ] && echo yes || echo no ))."
fi

exec uvicorn src.api:app --host 0.0.0.0 --port 8000
