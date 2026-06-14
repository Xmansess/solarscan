#!/usr/bin/env bash
set -euo pipefail

echo "[start] Applying database migrations..."
alembic upgrade head

echo "[start] Launching API on :8000"
exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
