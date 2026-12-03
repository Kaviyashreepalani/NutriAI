#!/usr/bin/env bash
# NutriAI: one command to set up and run the app on Linux or macOS.
#   ./run.sh          install (first time), migrate, seed, start API + web app
#   ./run.sh --skip-install   start faster when dependencies are already installed
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BACK="$ROOT/backend"; FRONT="$ROOT/frontend"
API_PORT="${API_PORT:-8001}"; WEB_PORT="${WEB_PORT:-5173}"
SKIP_INSTALL=false; [[ "${1:-}" == "--skip-install" ]] && SKIP_INSTALL=true

say() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31mError:\033[0m %s\n' "$*" >&2; exit 1; }

# 1. Tools
PY=""
for c in python3.13 python3.12 python3.11 python3; do
  if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then PY="$c"; break; fi
done
[[ -n "$PY" ]] || die "Python 3.11+ is required (Ubuntu: sudo apt install python3 python3-venv)."
command -v node >/dev/null || die "Node.js 18+ is required (https://nodejs.org)."
[[ "$(node -p 'process.versions.node.split(".")[0]')" -ge 18 ]] || die "Node.js 18+ is required."

# 2. Settings
if [[ ! -f "$BACK/.env" ]]; then
  cp "$ROOT/.env.example" "$BACK/.env"
  SECRET="$("$PY" -c 'import secrets; print(secrets.token_urlsafe(48))')"
  sed -i.bak "s|^SECRET_KEY=.*|SECRET_KEY=$SECRET|" "$BACK/.env" && rm -f "$BACK/.env.bak"
  echo
  echo "Created backend/.env. Paste your Supabase DATABASE_URL (asyncpg pooler URI),"
  read -r -p "or press Enter to edit the file yourself later: " DBURL
  if [[ -n "$DBURL" ]]; then
    DBURL="${DBURL/postgresql:\/\//postgresql+asyncpg://}"; DBURL="${DBURL/postgres:\/\//postgresql+asyncpg://}"
    "$PY" - "$BACK/.env" "$DBURL" <<'PY'
import sys, re
p, v = sys.argv[1], sys.argv[2]
s = open(p).read()
s = re.sub(r"^DATABASE_URL=.*$", lambda m: "DATABASE_URL=" + v, s, flags=re.M)
open(p, "w").write(s)
PY
  else
    die "Set DATABASE_URL in backend/.env, then run ./run.sh again."
  fi
  read -r -p "Gemini API key (optional, Enter to skip): " GKEY
  [[ -n "$GKEY" ]] && sed -i.bak "s|^GEMINI_API_KEY=.*|GEMINI_API_KEY=$GKEY|" "$BACK/.env" && rm -f "$BACK/.env.bak"
fi
grep -q "YOUR_PASSWORD" "$BACK/.env" && die "DATABASE_URL in backend/.env still has the placeholder. Edit it and rerun."

# 3. Dependencies
if [[ "$SKIP_INSTALL" == false || ! -d "$BACK/.venv" || ! -d "$FRONT/node_modules" ]]; then
  say "Installing backend packages"
  [[ -d "$BACK/.venv" ]] || "$PY" -m venv "$BACK/.venv"
  "$BACK/.venv/bin/pip" install -q --upgrade pip
  "$BACK/.venv/bin/pip" install -q -r "$BACK/requirements.txt"
  say "Installing frontend packages"
  (cd "$FRONT" && npm ci --no-audit --no-fund --loglevel=error)
fi

# 4. Database
say "Updating database tables"
(cd "$BACK" && .venv/bin/alembic upgrade head)
say "Loading ingredients, rules, articles and demo accounts"
(cd "$BACK" && .venv/bin/python -m app.seed.load)

# 5. Start
PIDS=()
cleanup() { echo; say "Stopping NutriAI"; kill "${PIDS[@]}" 2>/dev/null || true; wait 2>/dev/null || true; }
trap cleanup INT TERM EXIT

say "Starting API on http://127.0.0.1:$API_PORT"
(cd "$BACK" && exec .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port "$API_PORT") & PIDS+=($!)
for _ in $(seq 1 30); do curl -sf "http://127.0.0.1:$API_PORT/api/v1/health" >/dev/null 2>&1 && break; sleep 1; done
curl -sf "http://127.0.0.1:$API_PORT/api/v1/health" >/dev/null 2>&1 || die "API did not start. Check the messages above."

say "Starting web app on http://127.0.0.1:$WEB_PORT"
(cd "$FRONT" && NUTRIAI_API_URL="http://127.0.0.1:$API_PORT" exec npx vite --port "$WEB_PORT" --host 127.0.0.1 --strictPort) & PIDS+=($!)

echo
say "NutriAI is running. Open http://127.0.0.1:$WEB_PORT"
echo "    Demo sign-in: kavita.demo@nutriai.app / $(grep '^DEMO_PASSWORD=' "$BACK/.env" | cut -d= -f2-)"
echo "    Press Ctrl+C to stop."
wait
