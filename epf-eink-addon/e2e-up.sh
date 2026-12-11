#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# E2E helper: start the add-on server locally (outside HA) with the REAL
# Immich credentials from the git-ignored .env, so the firmware simulation
# (firmware/run-sim.sh with EPF_SIM_SERVER_URL) can run the full chain
#   real Immich -> add-on server -> virtual ESP32.
#
# Usage:  sh e2e-up.sh [start|stop|status|warmup]
# NOTE: this runs the Flask dev server from the TEST image (it has all deps
# + compiled cpy.so). It is a test harness, NOT the shipped runtime — the
# production image cannot self-start outside HA (bashio/with-contenv).
# The credentials reach Docker via a generated --env-file (.e2e-env,
# git-ignored) — never as command-line literals.
# ---------------------------------------------------------------------------
set -euo pipefail
cd "$(dirname "$0")"

NAME=epf-e2e
IMAGE=epf-eink-tests:local
PORT=5000
ENVFILE=.e2e-env

case "${1:-status}" in
  start)
    [ -f .env ] || { echo "e2e-up: .env missing (needs IMMICH_URL/IMMICH_API_KEY/IMMICH_ALBUM)"; exit 1; }
    # Build the docker --env-file from .env (CR stripped; values are only
    # ever copied line-wise, never embedded in this script).
    {
      echo "IMAGE_SOURCE=immich"
      echo "IMAGE_ORDER=random"
      grep -E '^(IMMICH_URL|IMMICH_API_KEY|ALBUM_NAME)=' .env | tr -d '\r'
    } > "$ENVFILE"
    chmod 600 "$ENVFILE" 2>/dev/null || true
    docker rm -f "$NAME" >/dev/null 2>&1 || true
    docker run -d --name "$NAME" -p "$PORT":5000 --env-file "$ENVFILE" \
      "$IMAGE" python3 app.py >/dev/null
    echo "e2e-up: container '$NAME' started on http://localhost:$PORT"
    ;;
  stop)
    docker rm -f "$NAME" >/dev/null && rm -f "$ENVFILE" && echo "e2e-up: stopped (env-file removed)"
    ;;
  status)
    docker ps --filter "name=$NAME" --format "{{.Names}} {{.Status}} {{.Ports}}"
    ;;
  warmup)
    # First /download is the heavy one (Immich resolve + original download +
    # dither). Do it once so the simulation's run is not timing-sensitive.
    echo "e2e-up: warming up /download (first call hits real Immich)..."
    # Real file, not /dev/null: Windows curl chokes on the MSYS /dev/null path.
    curl -s -o .e2e-warmup.bin -w "warmup /download: %{http_code}, %{size_download} bytes, %{time_total}s\n" \
      --max-time 110 -H "batteryCap: 4000" "http://localhost:$PORT/download"
    rm -f .e2e-warmup.bin
    curl -s --max-time 10 "http://localhost:$PORT/sleep"; echo
    ;;
  *)
    echo "usage: sh e2e-up.sh [start|stop|status|warmup]"; exit 1
    ;;
esac
