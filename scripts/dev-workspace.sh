#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
frontend_port="${FRONTEND_PORT:-3101}"
backend_port="${BACKEND_PORT:-8000}"
uvicorn="$root/backend/.venv/bin/uvicorn"

if [[ ! -x "$uvicorn" ]]; then
  echo "Backend environment missing. Install backend dependencies in backend/.venv first." >&2
  exit 1
fi

backend_pid=""
frontend_pid=""
cleanup() {
  [[ -z "$frontend_pid" ]] || kill "$frontend_pid" 2>/dev/null || true
  [[ -z "$backend_pid" ]] || kill "$backend_pid" 2>/dev/null || true
}
trap cleanup EXIT
trap 'exit 130' INT TERM

(
  cd "$root/backend"
  export CORS_ORIGINS="http://localhost:$frontend_port,http://127.0.0.1:$frontend_port,http://localhost:3000"
  exec "$uvicorn" app.main:app --host 127.0.0.1 --port "$backend_port"
) &
backend_pid=$!
(
  cd "$root/frontend"
  export NEXT_PUBLIC_API_BASE_URL="http://127.0.0.1:$backend_port"
  exec node node_modules/next/dist/bin/next dev --hostname 127.0.0.1 --port "$frontend_port"
) &
frontend_pid=$!
echo "Ellenor Events: http://localhost:$frontend_port (API: http://127.0.0.1:$backend_port)"
while kill -0 "$backend_pid" 2>/dev/null && kill -0 "$frontend_pid" 2>/dev/null; do
  sleep 1
done
echo "A development server stopped; shutting down the workspace." >&2
exit 1
