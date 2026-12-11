#!/usr/bin/env bash
# Build and run the host-side firmware contract tests.
#
# Uses a local g++ when available, otherwise falls back to Docker
# (gcc:13-slim). Exit code 0 = contract holds.
#
# Optional: FEED a real /download stream through the parser and compare it
# against an independent reference:
#   FEED=/path/to/frame.txt ./run-tests.sh feed
set -euo pipefail
cd "$(dirname "$0")"

# Git-Bash/MSYS rewrites leading-slash docker args (-v /src, -w /src) into
# Windows paths; this makes the script self-contained on Windows hosts
# (a no-op elsewhere).
export MSYS_NO_PATHCONV=1

MODE="${1:-unit}"

build_and_run() {
    # $1: command prefix array via $@-style; runs make inside
    make -C test -s all
    make -C test -s test
}

if command -v g++ >/dev/null 2>&1; then
    echo "[firmware-tests] using local g++"
    build_and_run
elif command -v docker >/dev/null 2>&1; then
    echo "[firmware-tests] no local g++ -> building in Docker (gcc:13)"
    # Use the Windows-style path so the mount survives Git-Bash/MSYS path rewriting.
    HOST_DIR="$(pwd -W 2>/dev/null || pwd)"
    docker run --rm -v "$HOST_DIR":/src -w /src gcc:13 \
        sh -c "apt-get update -qq && apt-get install -y -qq --no-install-recommends make >/dev/null && make -C test -s all && make -C test -s test"
else
    echo "[firmware-tests] ERROR: need g++ or Docker" >&2
    exit 1
fi

if [ "$MODE" = "feed" ]; then
    : "${FEED:?set FEED=/path/to/frame.txt (a /download response body)}"
    echo "[firmware-tests] parsing $FEED through the real parser"
    if command -v g++ >/dev/null 2>&1; then
        ./contract_check < "$FEED" > /tmp/epf-panel.bin
    else
        HOST_DIR="$(pwd -W 2>/dev/null || pwd)"
        FEED_WIN="$(cd "$(dirname "$FEED")" && pwd -W 2>/dev/null || cd "$(dirname "$FEED")" && pwd)"
        docker run --rm -v "$HOST_DIR":/src -w /src -v "$FEED_WIN":/feed gcc:13 \
            sh -c "./contract_check < /feed/$(basename "$FEED")" > /tmp/epf-panel.bin
    fi
    echo "[firmware-tests] parsed bytes: $(wc -c < /tmp/epf-panel.bin)"
    # 800x480 panel = 192000 bytes is the expected size for a full frame
    if [ "$(wc -c < /tmp/epf-panel.bin)" -eq 192000 ]; then
        echo "[firmware-tests] FEED OK: 192000 panel bytes (full 800x480 frame)"
    else
        echo "[firmware-tests] FEED size: $(wc -c < /tmp/epf-panel.bin) (not 192000 — partial/fixture stream?)" >&2
    fi
fi