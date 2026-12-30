#!/usr/bin/env bash
#
# Harborline Operations Hub — lab control script.
#
# WARNING: starts an intentionally vulnerable web application and exposes it
# through a public Cloudflare Quick Tunnel. Use it for training only and tear
# it down as soon as you are finished.
#
# Usage: ./lab.sh {up|down|clean|logs|url}

set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

WEB_PORT="${WEB_PORT:-8080}"
LOOT_PORT="${LOOT_PORT:-9999}"

WEB_URL_FILE="$ROOT_DIR/.tunnel_url"
WEB_PID_FILE="$ROOT_DIR/.tunnel.pid"
WEB_LOG="$ROOT_DIR/.tunnel.log"

LOOT_URL_FILE="$ROOT_DIR/.loot_url"
LOOT_PID_FILE="$ROOT_DIR/.loot-tunnel.pid"
LOOT_LOG="$ROOT_DIR/.loot-tunnel.log"

BIN_DIR="$ROOT_DIR/bin"
LOCAL_CLOUDFLARED="$BIN_DIR/cloudflared"
DOWNLOAD_MARKER="$BIN_DIR/.downloaded-by-lab"

CLOUDFLARED=""

if [[ -t 1 ]]; then
  C_RESET=$'\033[0m'
  C_DIM=$'\033[2m'
  C_GREEN=$'\033[32m'
  C_YELLOW=$'\033[33m'
  C_RED=$'\033[31m'
  C_BOLD=$'\033[1m'
else
  C_RESET=""
  C_DIM=""
  C_GREEN=""
  C_YELLOW=""
  C_RED=""
  C_BOLD=""
fi

log()  { printf '%s==>%s %s\n' "$C_DIM" "$C_RESET" "$*"; }
ok()   { printf '%s==>%s %s\n' "$C_GREEN" "$C_RESET" "$*"; }
warn() { printf '%swarning:%s %s\n' "$C_YELLOW" "$C_RESET" "$*" >&2; }
die()  { printf '%serror:%s %s\n' "$C_RED" "$C_RESET" "$*" >&2; exit 1; }

usage() {
  cat <<'EOF'
Harborline Operations Hub — lab control

Usage: ./lab.sh <command>

Commands:
  up      Build and start the lab, then open Cloudflare Quick Tunnels
          for the handbook (port 8080) and the request collector (port 9999)
  down    Stop the containers and tunnels (keeps the database volume)
  clean   Remove containers, volumes, tunnels, logs, and a downloaded cloudflared
  logs    Follow web + collector logs alongside tunnel status
  url     Print the active handbook tunnel URL

First run downloads and builds the Docker images, so it can take a few minutes.
EOF
}

# ------------------------------------------------------------------ helpers ---

read_pid() {
  local file="$1"
  [[ -f "$file" ]] || return 0
  tr -cd '0-9' < "$file" 2>/dev/null || true
}

read_url() {
  local file="$1"
  [[ -f "$file" ]] || return 0
  tr -d '[:space:]' < "$file" 2>/dev/null || true
}

pid_matches() {
  local pid="$1" needle="$2" cmd
  [[ -n "$pid" && "$pid" =~ ^[0-9]+$ ]] || return 1
  kill -0 "$pid" 2>/dev/null || return 1
  cmd="$(ps -p "$pid" -o args= 2>/dev/null || true)"
  [[ "$cmd" == *cloudflared* && "$cmd" == *"$needle"* ]]
}

http_ok() {
  local url="$1"
  if command -v curl >/dev/null 2>&1; then
    curl -fsS --max-time 2 "$url" >/dev/null 2>&1
  elif command -v wget >/dev/null 2>&1; then
    wget -q -T 2 -t 1 -O /dev/null "$url" >/dev/null 2>&1
  else
    return 1
  fi
}

port_in_use() {
  local port="$1"
  if command -v ss >/dev/null 2>&1; then
    ss -H -ltn 2>/dev/null | awk '{print $4}' | grep -Eq "[:.]${port}$"
  elif command -v lsof >/dev/null 2>&1; then
    lsof -nP -iTCP:"$port" -sTCP:LISTEN -t >/dev/null 2>&1
  else
    (exec 3<>"/dev/tcp/127.0.0.1/${port}") >/dev/null 2>&1
  fi
}

docker_available() {
  command -v docker >/dev/null 2>&1 \
    && docker compose version >/dev/null 2>&1 \
    && docker info >/dev/null 2>&1
}

require_docker() {
  command -v docker >/dev/null 2>&1 \
    || die "Docker is not installed or not on PATH. Install Docker Engine and try again."
  docker compose version >/dev/null 2>&1 \
    || die "Docker Compose v2 is required ('docker compose'). Update Docker or install the Compose plugin."
  docker info >/dev/null 2>&1 \
    || die "The Docker daemon is not reachable. Start Docker, wait for it to finish starting, then try again."
  if ! command -v curl >/dev/null 2>&1 && ! command -v wget >/dev/null 2>&1; then
    die "curl or wget is required to download cloudflared and check readiness."
  fi
}

ensure_cloudflared() {
  if command -v cloudflared >/dev/null 2>&1; then
    CLOUDFLARED="$(command -v cloudflared)"
    return 0
  fi

  if [[ -x "$LOCAL_CLOUDFLARED" ]]; then
    CLOUDFLARED="$LOCAL_CLOUDFLARED"
    return 0
  fi

  local asset url tmp
  case "$(uname -s)-$(uname -m)" in
    Linux-x86_64|Linux-amd64) asset="cloudflared-linux-amd64" ;;
    Linux-aarch64|Linux-arm64) asset="cloudflared-linux-arm64" ;;
    *)
      die "cloudflared is not installed, and automatic download only supports Linux x86_64/arm64. Install cloudflared from https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/ and try again."
      ;;
  esac

  url="https://github.com/cloudflare/cloudflared/releases/latest/download/${asset}"
  tmp="${LOCAL_CLOUDFLARED}.download"
  mkdir -p "$BIN_DIR"
  rm -f "$tmp"

  log "cloudflared was not found; downloading the official binary to ./bin/cloudflared"

  if command -v curl >/dev/null 2>&1; then
    if ! curl -fL --retry 3 --retry-delay 2 --connect-timeout 15 --max-time 300 -o "$tmp" "$url"; then
      rm -f "$tmp"
      die "Could not download cloudflared from GitHub. Check your connection, or install cloudflared on PATH and try again."
    fi
  else
    if ! wget -q --show-progress --timeout=20 --tries=3 -O "$tmp" "$url"; then
      rm -f "$tmp"
      die "Could not download cloudflared from GitHub. Check your connection, or install cloudflared on PATH and try again."
    fi
  fi

  chmod +x "$tmp"
  if ! "$tmp" --version >/dev/null 2>&1; then
    rm -f "$tmp"
    die "The downloaded cloudflared binary could not be executed. Install cloudflared manually and try again."
  fi

  mv "$tmp" "$LOCAL_CLOUDFLARED"
  touch "$DOWNLOAD_MARKER"
  CLOUDFLARED="$LOCAL_CLOUDFLARED"
}

wait_for_url() {
  local logfile="$1" pidfile="$2" timeout="${3:-40}"
  local deadline=$((SECONDS + timeout)) url pid

  while (( SECONDS < deadline )); do
    if [[ -f "$logfile" ]]; then
      url="$(grep -oE 'https://[a-zA-Z0-9-]+\.trycloudflare\.com' "$logfile" 2>/dev/null | head -n 1 || true)"
      if [[ -n "$url" ]]; then
        printf '%s\n' "$url"
        return 0
      fi
    fi

    pid="$(read_pid "$pidfile")"
    if [[ -n "$pid" ]] && ! kill -0 "$pid" 2>/dev/null; then
      return 1
    fi
    sleep 0.4
  done
  return 1
}

stop_tunnel() {
  local pidfile="$1" pattern="$2" pid i

  pid="$(read_pid "$pidfile")"
  if [[ -n "$pid" ]] && kill -0 "$pid" 2>/dev/null; then
    kill "$pid" 2>/dev/null || true
    for (( i = 0; i < 30; i++ )); do
      kill -0 "$pid" 2>/dev/null || break
      sleep 0.1
    done
    if kill -0 "$pid" 2>/dev/null; then
      kill -9 "$pid" 2>/dev/null || true
    fi
  fi
  rm -f "$pidfile"

  # Fallback for tunnels whose PID file was lost or which spawned helpers.
  pkill -f -- "$pattern" 2>/dev/null || true
}

start_collector_tunnel() {
  local url

  if pid_matches "$(read_pid "$LOOT_PID_FILE")" "http://localhost:${LOOT_PORT}" \
    && [[ -n "$(read_url "$LOOT_URL_FILE")" ]]; then
    return 0
  fi

  rm -f "$LOOT_URL_FILE"
  : > "$LOOT_LOG"
  nohup "$CLOUDFLARED" tunnel --url "http://localhost:${LOOT_PORT}" >"$LOOT_LOG" 2>&1 </dev/null &
  printf '%s\n' "$!" > "$LOOT_PID_FILE"

  if url="$(wait_for_url "$LOOT_LOG" "$LOOT_PID_FILE" 40)"; then
    printf '%s\n' "$url" > "$LOOT_URL_FILE"
    return 0
  fi

  warn "The request-collector tunnel could not be started. The handbook tunnel is still running."
  warn "See $LOOT_LOG, then run './lab.sh down && ./lab.sh up' to try again."
  stop_tunnel "$LOOT_PID_FILE" "cloudflared tunnel --url http://localhost:${LOOT_PORT}"
  return 1
}

print_summary() {
  local web_url="$1" loot_url="${2:-}"

  printf '\n%s%sHarborline Operations Hub is online%s\n\n' "$C_BOLD" "$C_GREEN" "$C_RESET"
  printf '  %-12s %s\n' "Handbook" "$web_url"
  if [[ -n "$loot_url" ]]; then
    printf '  %-12s %s\n' "Collector" "$loot_url"
  else
    printf '  %-12s %s\n' "Collector" "(unavailable — see .loot-tunnel.log)"
  fi
  printf '\n  Demo account  maya.chen@harborline.example / Harborline!2026\n'
  printf '  Walkthrough   README.md\n'
  printf '  Stop          ./lab.sh down     Full reset  ./lab.sh clean\n'
  printf '  Follow logs   ./lab.sh logs\n\n'
}

# ---------------------------------------------------------------- commands ---

cmd_up() {
  require_docker
  ensure_cloudflared

  local existing_url web_url loot_url
  existing_url="$(read_url "$WEB_URL_FILE")"

  if [[ -n "$existing_url" ]] \
    && pid_matches "$(read_pid "$WEB_PID_FILE")" "http://localhost:${WEB_PORT}" \
    && http_ok "http://localhost:${WEB_PORT}/healthz"; then
    log "The lab is already running."
    start_collector_tunnel || true
    print_summary "$existing_url" "$(read_url "$LOOT_URL_FILE")"
    return 0
  fi

  # Clear stale state from a previous run that did not shut down cleanly.
  stop_tunnel "$WEB_PID_FILE" "cloudflared tunnel --url http://localhost:${WEB_PORT}"
  stop_tunnel "$LOOT_PID_FILE" "cloudflared tunnel --url http://localhost:${LOOT_PORT}"
  rm -f "$WEB_URL_FILE" "$LOOT_URL_FILE"

  # Containers left behind by an interrupted or failed run would hold the
  # ports; clear this project's own leftovers before checking for conflicts.
  if [[ -n "$(docker compose ps -a -q 2>/dev/null || true)" ]]; then
    log "Removing containers left over from a previous run"
    docker compose down >/dev/null 2>&1 || true
  fi

  if port_in_use "$WEB_PORT"; then
    die "Port ${WEB_PORT} is already in use. Stop the process using it and try again."
  fi
  if port_in_use "$LOOT_PORT"; then
    die "Port ${LOOT_PORT} is already in use (needed by the request collector). Stop the process using it and try again."
  fi

  log "Building and starting the containers (the first build can take a few minutes)"
  if ! docker compose up --build -d; then
    die "Docker Compose failed to start the lab. See the output above for details."
  fi

  log "Waiting for the web app on http://localhost:${WEB_PORT}"
  local ready=0 i
  for (( i = 1; i <= 30; i++ )); do
    if http_ok "http://localhost:${WEB_PORT}/healthz"; then
      ready=1
      break
    fi
    sleep 1
  done

  if (( ready == 0 )); then
    warn "The web app did not respond within 30 seconds. Recent container output:"
    docker compose ps || true
    docker compose logs --tail=50 web || true
    die "The lab did not become ready. Check the logs above, then run ./lab.sh down."
  fi

  log "Opening a Cloudflare Quick Tunnel for the handbook"
  : > "$WEB_LOG"
  nohup "$CLOUDFLARED" tunnel --url "http://localhost:${WEB_PORT}" >"$WEB_LOG" 2>&1 </dev/null &
  printf '%s\n' "$!" > "$WEB_PID_FILE"

  if ! web_url="$(wait_for_url "$WEB_LOG" "$WEB_PID_FILE" 40)"; then
    warn "No tunnel URL appeared within 40 seconds. Last lines of $WEB_LOG:"
    tail -n 25 "$WEB_LOG" >&2 || true
    stop_tunnel "$WEB_PID_FILE" "cloudflared tunnel --url http://localhost:${WEB_PORT}"
    docker compose down >/dev/null 2>&1 || true
    die "Could not start the Cloudflare Quick Tunnel. Check outbound network access, then try ./lab.sh up again."
  fi
  printf '%s\n' "$web_url" > "$WEB_URL_FILE"

  # Give the collector container a moment, then expose it over its own HTTPS
  # tunnel so the injected browser script can reach it without mixed content.
  for (( i = 1; i <= 10; i++ )); do
    http_ok "http://localhost:${LOOT_PORT}/healthz" && break
    sleep 0.5
  done

  log "Opening a Cloudflare Quick Tunnel for the request collector"
  start_collector_tunnel || true
  loot_url="$(read_url "$LOOT_URL_FILE")"

  print_summary "$web_url" "$loot_url"
}

cmd_down() {
  log "Stopping Cloudflare Quick Tunnels"
  stop_tunnel "$WEB_PID_FILE" "cloudflared tunnel --url http://localhost:${WEB_PORT}"
  stop_tunnel "$LOOT_PID_FILE" "cloudflared tunnel --url http://localhost:${LOOT_PORT}"
  rm -f "$WEB_URL_FILE" "$LOOT_URL_FILE"

  if docker_available; then
    log "Stopping containers (the database volume is preserved)"
    if ! docker compose down; then
      die "Docker Compose could not stop the containers cleanly. Check Docker and run ./lab.sh clean if needed."
    fi
  else
    warn "Docker is not available, so the containers could not be stopped by this script."
  fi

  ok "Lab stopped. Tunnels are closed and the database volume was kept for inspection."
}

cmd_clean() {
  local compose_failed=0

  log "Stopping Cloudflare Quick Tunnels"
  stop_tunnel "$WEB_PID_FILE" "cloudflared tunnel --url http://localhost:${WEB_PORT}"
  stop_tunnel "$LOOT_PID_FILE" "cloudflared tunnel --url http://localhost:${LOOT_PORT}"

  if docker_available; then
    log "Removing containers, networks, and database volume"
    docker compose down -v --remove-orphans || compose_failed=1
  else
    warn "Docker is not available, so containers and volumes could not be removed by this script."
  fi

  rm -f "$WEB_URL_FILE" "$WEB_PID_FILE" "$WEB_LOG" \
        "$LOOT_URL_FILE" "$LOOT_PID_FILE" "$LOOT_LOG"

  if [[ -f "$DOWNLOAD_MARKER" ]]; then
    rm -f "$LOCAL_CLOUDFLARED" "$DOWNLOAD_MARKER"
    rmdir "$BIN_DIR" 2>/dev/null || true
    log "Removed the downloaded cloudflared binary from ./bin"
  fi

  if (( compose_failed )); then
    warn "Some containers or volumes may remain. Check 'docker compose ps -a' and remove them manually."
    return 1
  fi

  ok "Lab cleaned. All containers, volumes, tunnels, logs, and generated files are gone."
}

cmd_url() {
  local url pid
  url="$(read_url "$WEB_URL_FILE")"
  pid="$(read_pid "$WEB_PID_FILE")"

  if [[ "$url" =~ ^https://[a-zA-Z0-9-]+\.trycloudflare\.com$ ]] \
    && pid_matches "$pid" "http://localhost:${WEB_PORT}"; then
    printf '%s\n' "$url"
  else
    printf 'No active tunnel. Run ./lab.sh up first.\n'
    return 1
  fi
}

show_tunnel_log() {
  local label="$1" file="$2" lines="$3"
  if [[ -f "$file" ]]; then
    printf '%s%s (last %s lines)%s\n' "$C_DIM" "$label" "$lines" "$C_RESET"
    tail -n "$lines" "$file" || true
    printf '\n'
  fi
}

cmd_logs() {
  if ! docker_available; then
    die "Docker is not available. Start Docker and bring the lab up with ./lab.sh up."
  fi

  local url loot_url
  url="$(read_url "$WEB_URL_FILE")"
  loot_url="$(read_url "$LOOT_URL_FILE")"
  printf 'Handbook tunnel : %s\n' "${url:-not running}"
  printf 'Collector tunnel: %s\n\n' "${loot_url:-not running}"

  show_tunnel_log "cloudflared (handbook tunnel)" "$WEB_LOG" 15
  show_tunnel_log "cloudflared (collector tunnel)" "$LOOT_LOG" 15

  # Follow container logs, including the collector, where stolen parameters
  # show up as JSON lines prefixed with "[loot]".
  exec docker compose logs -f --tail=40 web loot
}

# --------------------------------------------------------------------- main ---

case "${1:-}" in
  up)    cmd_up ;;
  down)  cmd_down ;;
  clean) cmd_clean ;;
  logs)  cmd_logs ;;
  url)   cmd_url ;;
  help|-h|--help)
    usage
    ;;
  "")
    usage >&2
    exit 1
    ;;
  *)
    printf 'Unknown command: %s\n\n' "$1" >&2
    usage >&2
    exit 1
    ;;
esac
