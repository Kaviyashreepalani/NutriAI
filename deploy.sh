#!/usr/bin/env bash
# NutriAI: build and run the whole app on this computer at one address.
#
#   ./deploy.sh            build, migrate, seed and start    -> http://127.0.0.1:8080
#   ./deploy.sh stop       stop the app and its local database
#   ./deploy.sh restart    stop, then build and start
#   ./deploy.sh status     show what is running
#   ./deploy.sh logs       follow the app log
#   ./deploy.sh check      run every automated check (backend, frontend, translations)
#
# Data lives in a private PostgreSQL that this script runs for you, so the database named in backend/.env
# (for example Supabase) is never touched. To deploy against another database instead:
#   NUTRIAI_DATABASE_URL='postgresql+asyncpg://user:pass@host:5432/db' ./deploy.sh
#
# Settings (environment variables): PORT=8080  HOST=127.0.0.1  PG_PORT=5544  NUTRIAI_PG_HOME=~/.local/share/nutriai-pg
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACK="$ROOT/backend"; FRONT="$ROOT/frontend"; RUN="$ROOT/.run"
PORT="${PORT:-8080}"; HOST="${HOST:-127.0.0.1}"; PG_PORT="${PG_PORT:-5544}"
PG_HOME="${NUTRIAI_PG_HOME:-$HOME/.local/share/nutriai-pg}"
PG_VERSION="17.12.0-beta.19"
PG_BIN="$PG_HOME/package/native/bin"; PG_DATA="$PG_HOME/data"
PID_FILE="$RUN/app.pid"; LOG="$RUN/app.log"
URL="http://$HOST:$PORT"
PY="$BACK/.venv/bin/python"

say() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }
die() { printf '\033[1;31mError:\033[0m %s\n' "$*" >&2; exit 1; }

# The app process we started, if it is still ours and alive (guards against a reused process id).
app_pid() {
  [[ -f "$PID_FILE" ]] || return 1
  local pid; pid="$(cat "$PID_FILE")"
  [[ "$pid" =~ ^[0-9]+$ ]] && ps -p "$pid" -o args= 2>/dev/null | grep -q "uvicorn app.main:app" && echo "$pid"
}
pg_running() { [[ -x "$PG_BIN/pg_ctl" ]] && "$PG_BIN/pg_ctl" -D "$PG_DATA" status >/dev/null 2>&1; }

install_dependencies() {
  command -v node >/dev/null || die "Node.js 18+ is required (https://nodejs.org)."
  if [[ ! -x "$PY" ]]; then
    local sys=""
    for c in python3.13 python3.12 python3.11 python3; do
      if command -v "$c" >/dev/null && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 11))'; then sys="$c"; break; fi
    done
    [[ -n "$sys" ]] || die "Python 3.11+ is required."
    say "Creating the Python environment"; "$sys" -m venv "$BACK/.venv"
  fi
  # Reinstall only when the dependency lists change.
  mkdir -p "$RUN"
  local want; want="$(cat "$BACK/requirements.txt" "$FRONT/package-lock.json" | sha256sum | cut -d' ' -f1)"
  if [[ "$(cat "$RUN/deps.sha" 2>/dev/null)" != "$want" || ! -d "$FRONT/node_modules" ]]; then
    say "Installing packages"
    "$PY" -m pip install -q -r "$BACK/requirements.txt"
    (cd "$FRONT" && npm ci --no-audit --no-fund --loglevel=error)
    echo "$want" > "$RUN/deps.sha"
  fi
  if [[ ! -f "$BACK/.env" ]]; then
    say "Creating backend/.env with a new secret key"
    local secret; secret="$("$PY" -c 'import secrets; print(secrets.token_urlsafe(48))')"
    sed "s|^SECRET_KEY=.*|SECRET_KEY=$secret|" "$ROOT/.env.example" > "$BACK/.env"; chmod 600 "$BACK/.env"
  fi
}

start_postgres() {
  if [[ ! -x "$PG_BIN/postgres" ]]; then
    [[ "$(uname -s)-$(uname -m)" == "Linux-x86_64" ]] || die "The bundled database needs Linux x86-64. Set NUTRIAI_DATABASE_URL to use your own PostgreSQL."
    say "Downloading PostgreSQL (first run only)"
    mkdir -p "$PG_HOME"
    # npm verifies the package's published checksum.
    (cd "$PG_HOME" && npm pack --silent "@embedded-postgres/linux-x64@$PG_VERSION" >/dev/null && tar xzf embedded-postgres-linux-x64-*.tgz \
      && rm -f embedded-postgres-linux-x64-*.tgz && cd package && node scripts/hydrate-symlinks.js)
    chmod +x "$PG_BIN"/*
  fi
  if [[ ! -f "$PG_DATA/PG_VERSION" ]]; then
    say "Creating the local database"
    "$PG_BIN/initdb" -D "$PG_DATA" -U nutriai --auth=trust -E UTF8 --locale=C >/dev/null
  fi
  if ! pg_running; then
    say "Starting the local database on port $PG_PORT"
    # It listens on this computer only.
    "$PG_BIN/pg_ctl" -D "$PG_DATA" -l "$PG_HOME/pg.log" -w -o "-p $PG_PORT -c listen_addresses=127.0.0.1 -k /tmp" start >/dev/null \
      || die "PostgreSQL did not start. See $PG_HOME/pg.log"
  fi
  "$PY" - "$PG_PORT" <<'PY'
import sys, psycopg2
c = psycopg2.connect(host="127.0.0.1", port=int(sys.argv[1]), user="nutriai", dbname="postgres"); c.autocommit = True
cur = c.cursor(); cur.execute("SELECT 1 FROM pg_database WHERE datname = 'nutriai'")
if not cur.fetchone():
    cur.execute("CREATE DATABASE nutriai")
PY
}

use_database() {
  if [[ -n "${NUTRIAI_DATABASE_URL:-}" ]]; then
    export DATABASE_URL="$NUTRIAI_DATABASE_URL"
  else
    start_postgres
    export DATABASE_URL="postgresql+asyncpg://nutriai@127.0.0.1:$PG_PORT/${1:-nutriai}"
  fi
  export DATABASE_DIRECT_URL=""
}

start() {
  local pid
  if pid="$(app_pid)"; then say "NutriAI is already running (process $pid): $URL"; return; fi
  if (exec 3<>"/dev/tcp/$HOST/$PORT") 2>/dev/null; then die "Port $PORT is in use by another program. Try: PORT=8090 ./deploy.sh"; fi
  install_dependencies
  use_database

  # Independent steps, so they run together: the web build, and the database update.
  say "Building the web app and updating the database"
  (cd "$FRONT" && npm run -s i18n:check && npx tsc --noEmit && npx vite build --logLevel warn) >"$RUN/build.log" 2>&1 & local build=$!
  (cd "$BACK" && .venv/bin/alembic upgrade head && "$PY" -m app.seed.load) >"$RUN/migrate.log" 2>&1 & local migrate=$!
  wait "$migrate" || { tail -20 "$RUN/migrate.log"; kill "$build" 2>/dev/null || true; die "The database update failed. Full log: $RUN/migrate.log"; }
  wait "$build" || { tail -20 "$RUN/build.log"; die "The web build failed. Full log: $RUN/build.log"; }

  say "Starting NutriAI"
  (
    cd "$BACK"
    export WEB_DIST_DIR="$FRONT/dist" LOCAL_STORAGE_DIR="$RUN/uploads" FRONTEND_URL="$URL"
    nohup setsid .venv/bin/python -m uvicorn app.main:app --host "$HOST" --port "$PORT" >>"$LOG" 2>&1 </dev/null &
    echo $! > "$PID_FILE"
  )
  for _ in $(seq 1 60); do
    if curl -sf "$URL/api/v1/health" 2>/dev/null | grep -q '"database":true'; then
      echo; say "NutriAI is running: $URL"
      echo "    Demo accounts are on the sign-in page. Stop with: ./deploy.sh stop"
      return
    fi
    app_pid >/dev/null || break
    sleep 0.5
  done
  tail -20 "$LOG"; die "NutriAI did not start. Full log: $LOG"
}

stop() {
  local pid
  if pid="$(app_pid)"; then
    kill "$pid"; for _ in $(seq 1 20); do ps -p "$pid" >/dev/null || break; sleep 0.25; done
    say "Stopped NutriAI"
  else say "NutriAI is not running"; fi
  rm -f "$PID_FILE"
  if [[ "${1:-}" != "--keep-db" ]] && pg_running; then "$PG_BIN/pg_ctl" -D "$PG_DATA" -m fast -w stop >/dev/null; say "Stopped the local database (data is kept)"; fi
}

check() {
  install_dependencies
  use_database nutriai_test
  if [[ -z "${NUTRIAI_DATABASE_URL:-}" ]]; then
    # Tests get their own database, so they never change what you see in the app.
    "$PY" -c "
import psycopg2
c = psycopg2.connect(host='127.0.0.1', port=$PG_PORT, user='nutriai', dbname='postgres'); c.autocommit = True
cur = c.cursor(); cur.execute(\"SELECT 1 FROM pg_database WHERE datname = 'nutriai_test'\")
cur.fetchone() or cur.execute('CREATE DATABASE nutriai_test')"
  fi
  export GEMINI_API_KEY="" ANTHROPIC_API_KEY="" AUTH_RATE_LIMIT_PER_MINUTE=500 LOCAL_STORAGE_DIR="$RUN/test-uploads"
  (cd "$BACK" && .venv/bin/alembic upgrade head && "$PY" -m app.seed.load) >"$RUN/check-db.log" 2>&1 || { tail -20 "$RUN/check-db.log"; die "Test database setup failed."; }
  local names=() pids=() failed=0
  job() { local n="$1"; shift; ("$@") >"$RUN/check-$n.log" 2>&1 & names+=("$n"); pids+=($!); }
  job backend-api   bash -c "cd '$BACK' && .venv/bin/python -m pytest -q tests/test_api_flow.py"
  job backend-rules bash -c "cd '$BACK' && .venv/bin/python -m pytest -q --ignore tests/test_api_flow.py --ignore tests/test_no_crash.py"
  job backend-no-crash bash -c "cd '$BACK' && .venv/bin/python -m pytest -q tests/test_no_crash.py"
  job types         bash -c "cd '$FRONT' && npx tsc --noEmit"
  job translations  bash -c "cd '$FRONT' && npm run -s i18n:check"
  job frontend      bash -c "cd '$FRONT' && npm test --silent"
  for i in "${!pids[@]}"; do
    if wait "${pids[$i]}"; then printf '  \033[32mpass\033[0m  %s\n' "${names[$i]}"; else failed=1; printf '  \033[31mFAIL\033[0m  %s\n' "${names[$i]}"; tail -25 "$RUN/check-${names[$i]}.log"; fi
  done
  [[ $failed == 0 ]] || die "Some checks failed."
  say "All checks passed"
}

case "${1:-start}" in
  start) start ;;
  stop) stop ;;
  restart) stop --keep-db; start ;;
  status)
    if pid="$(app_pid)"; then echo "App:      running (process $pid) at $URL"; else echo "App:      stopped"; fi
    if pg_running; then echo "Database: running on 127.0.0.1:$PG_PORT"; else echo "Database: stopped"; fi ;;
  logs) tail -n 50 -f "$LOG" ;;
  check) check ;;
  *) sed -n '2,17p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 1 ;;
esac
