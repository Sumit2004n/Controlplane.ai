#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export PATH="$HOME/.local/bin:$PATH"
export DEMO_MODE="${DEMO_MODE:-true}"
export DATABASE_URL="${DATABASE_URL:-sqlite:///$ROOT/backend/controlplane.db}"

cd "$ROOT/backend"
python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACK_PID=$!
cd "$ROOT/frontend"
npm run dev -- --hostname 0.0.0.0 --port 3000 &
FRONT_PID=$!
trap 'kill $BACK_PID $FRONT_PID 2>/dev/null || true' EXIT
echo "ControlPlane.ai"
echo "  API        http://localhost:8000/docs"
echo "  Dashboard  http://localhost:3000"
wait
