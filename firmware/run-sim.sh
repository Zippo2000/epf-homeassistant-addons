#!/usr/bin/env bash
# Build and run the firmware "digital twin" simulation.
#
# Compiles the REAL epd7in3e.ino (plus epd7in3e.cpp / epdif.cpp /
# src/frame_parser.h) on the host against the mock Arduino layer in
# sim/arduino/, and runs the sketch against a local HTTP server that serves
# the add-on's /download + /sleep wire format over real TCP sockets.
#
# Uses a local g++ when available, otherwise falls back to Docker (gcc:13).
# Exit code 0 = all scenarios passed.
set -euo pipefail
cd "$(dirname "$0")"

# Git-Bash/MSYS rewrites leading-slash docker args (-v /src, -w /src) into
# Windows paths; this makes the script self-contained on Windows hosts
# (a no-op elsewhere).
export MSYS_NO_PATHCONV=1

if command -v g++ >/dev/null 2>&1; then
    echo "[firmware-sim] using local g++"
    make -C sim -s all
    make -C sim -s test
elif command -v docker >/dev/null 2>&1; then
    echo "[firmware-sim] no local g++ -> building in Docker (gcc:13)"
    # Windows-style path so the mount survives Git-Bash/MSYS path rewriting.
    HOST_DIR="$(pwd -W 2>/dev/null || pwd)"
    docker run --rm -v "$HOST_DIR":/src -w /src gcc:13 \
        sh -c "command -v make >/dev/null || (apt-get update -qq && apt-get install -y -qq --no-install-recommends make >/dev/null); make -C sim -s all && make -C sim -s test"
else
    echo "[firmware-sim] ERROR: need g++ or Docker" >&2
    exit 1
fi
