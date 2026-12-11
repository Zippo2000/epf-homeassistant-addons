#!/usr/bin/env bash
# ---------------------------------------------------------------------------
# FULLY VIRTUALIZED E2E RUN: real Immich -> add-on server -> virtual ESP32.
#
# Chain:
#   [real Immich]  <-HTTP-  [add-on container :5000]
#                                  ^
#   [recording proxy :5001] -------|  (forwards + records the /download frame)
#                                  ^
#   [firmware sim (real epd7in3e.ino compiled on host)]  EPF_SIM_SERVER_URL=:5001
#
# Afterwards e2e-check.py decodes the RECORDED frame independently (Python)
# and compares it byte-exactly against the panel bytes the sketch streamed
# through its real parser.
#
# Usage:  sh run-e2e.sh            (full run; needs .env with Immich creds)
#         docker must be running. Cleans up its containers/artifacts on exit.
# ---------------------------------------------------------------------------
set -euo pipefail
cd "$(dirname "$0")"

# Windows-style path of the firmware dir so Docker volume mounts survive
# Git-Bash/MSYS (same pattern as firmware/run-sim.sh).
FW_DIR="$(cd ../firmware && pwd -W)"
ADDON_DIR="$(pwd -W)"
FRAME_REC="$FW_DIR/.e2e-frame.bin"
PANEL_DUMP="$FW_DIR/.e2e-panel.bin"
ADDON_IMAGE=epf-eink-tests:local

cleanup() {
    docker rm -f epf-e2e epf-e2e-proxy >/dev/null 2>&1 || true
    rm -f "$FRAME_REC" "$PANEL_DUMP" "$FW_DIR/.e2e-warmup.bin" .e2e-env
}
trap cleanup EXIT

echo "== 1/5  add-on server (test image + real Immich creds from .env) =="
sh e2e-up.sh start
for i in $(seq 1 30); do
    if curl -s --max-time 3 http://localhost:5000/health 2>/dev/null | grep -q healthy; then
        echo "   health: OK"; break
    fi
    [ "$i" = 30 ] && { echo "   FAIL: add-on never became healthy"; docker logs epf-e2e 2>&1 | tail -5; exit 1; }
    sleep 1
done

echo "== 2/5  recording proxy (:5001 -> :5000) =="
docker rm -f epf-e2e-proxy >/dev/null 2>&1 || true
docker run -d --name epf-e2e-proxy -p 5001:5001 -v "$FW_DIR":/src -v "$ADDON_DIR":/addon \
    "$ADDON_IMAGE" python3 /addon/e2e-proxy.py 5001 host.docker.internal 5000 /src/.e2e-frame.bin >/dev/null
sleep 1

echo "== 3/5  warmup /download (first call: real Immich fetch + dither) =="
# Real file, not /dev/null: Windows curl chokes on the MSYS /dev/null path.
curl -s -o "$FW_DIR/.e2e-warmup.bin" -w "   %{http_code}, %{size_download} bytes, %{time_total}s\n" \
    --max-time 110 -H "batteryCap: 4000" http://localhost:5000/download
rm -f "$FW_DIR/.e2e-warmup.bin"

echo "== 4/5  firmware simulation (real sketch) against the chain =="
docker run --rm -v "$FW_DIR":/src -w /src \
    -e EPF_SIM_SERVER_URL=http://host.docker.internal:5001 \
    -e EPF_SIM_DUMP=/src/.e2e-panel.bin \
    gcc:13 sh -c "command -v make >/dev/null || (apt-get update -qq && apt-get install -y -qq --no-install-recommends make >/dev/null); make -C sim -s all && make -C sim -s test"

echo "== 5/5  independent byte-compare (Python decode vs panel dump) =="
docker run --rm -v "$FW_DIR":/src -v "$ADDON_DIR":/addon \
    "$ADDON_IMAGE" python3 /addon/e2e-check.py /src/.e2e-frame.bin /src/.e2e-panel.bin

echo "E2E RUN: PASSED"
