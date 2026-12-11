# EPF Frame Firmware (ESP32)

The firmware for the physical photo frame: a **FireBeetle 2 ESP32-E** driving a
**Waveshare 7.3″ Spectra-6 (E630S) e-paper panel (800 × 480, 6 colours)**, plus
battery and a single button. It is a thin HTTP client + display driver — **all
image processing happens on the server** (the `epf-eink-addon` add-on in this
repository).

> **History:** this firmware lived in the sibling repo
> [`Zippo2000/EPF/Arduino`](https://github.com/Zippo2000/EPF) until the
> migration of 2026-12-11 (commit *"feat(firmware): migrate ESP32 firmware…"* —
> the original commit history is preserved in `git log -- firmware/`).
> `EPF` is now a legacy archive; **this directory is the canonical home**.

## Layout

| Path | Purpose |
|---|---|
| `epd7in3e.ino` | main sketch: wake/sleep cycle, HTTP fetch, captive-portal provisioning |
| `epd7in3e.cpp/.h` | Waveshare E630S panel driver (SPI commands, LUTs) |
| `epdif.cpp/.h` | low-level SPI/interface helpers |
| `WifiCaptive.*`, `WifiCaptivePage.h` | SoftAP captive portal (server URL + up to 5 Wi-Fi profiles, stored in NVS) |
| `filesystem.*` | SPIFFS helpers |
| `config.h`, `button.h` | pins, timings, button handling |
| `src/frame_parser.h` | **the wire-contract state machine** — the one copy of the hex-token parser, shared with the host tests below |
| `test/` | host-side contract tests (plain g++, no Arduino toolchain) |
| `run-tests.sh` | build + run the contract tests (local g++ or Docker `gcc:13`) |
| `sim/` | **sketch-level simulation**: the real sketch compiled against a mock Arduino layer, run against a local HTTP server (see below) |
| `run-sim.sh` | build + run the simulation (local g++ or Docker `gcc:13`) |

## The wire contract (read this before changing anything)

The frame is the coupling point between this firmware and the add-on server.
Both sides are pinned by tests — **change one side without the other turns the
test suites red, by design.**

### `GET {base}/download` → one frame

- Request header from the device: `batteryCap: <millivolts>`.
- Response `200`, `text/plain`: the dithered frame as **two-digit uppercase-hex
  tokens** (`00`–`FF`), comma-separated, `,\n` after every 16 tokens, **no
  closing `};`** (the legacy standalone EPF emitted one; the parser would turn
  `};` into a spurious `0x00` — see `test_legacy_closing_brace_becomes_zero`).
- Each token is one panel byte: **two 4-bit Spectra-6 palette indices per byte,
  high nibble = even column, low nibble = odd column**. 800 × 480 pixels →
  **192 000 bytes**.
- Response header `X-Photo-Url` carries an Immich deep link (informational;
  the firmware does not consume it yet).
- Errors: `404` (no album/images), `500` (server failure — the firmware
  retries once; `202` is tolerated defensively).

### `GET {base}/sleep` → hibernate duration

- Response `200` JSON; the only consumed field is **`sleep_duration`
  (milliseconds)**. Timestamps (`current_time`, `next_wakeup`) are
  informational. The device never grows its own schedule — the server owns
  the sleep window.

### Palette (6 colours, fixed order)

```
index 0 (0,0,0) black      index 3 (191,0,0)  red
index 1 (255,255,255) white index 4 (100,64,255) blue
index 2 (255,243,56) yellow  index 5 (67,138,28) green
```

The server remaps nearest-palette indices `> 3` by `+1` (panel LUT order);
that remap is part of the contract (pinned server-side in
`epf-eink-addon/tests/test_frame_contract.py`).

**Invariant:** any change to colour depth, packing, geometry, or delimiters
must land in *this* repo and the add-on **in the same change**, and both test
suites must pass:

```bash
sh firmware/run-tests.sh                                  # device side (C++)
docker run --rm epf-eink-tests:local /run.sh              # server side (pytest, L0)
```

## Building & flashing

Standard Arduino toolchain (or PlatformIO), board *ESP32 dev module*:

1. Open `epd7in3e.ino` (the `src/` include resolves relative to the sketch dir).
2. Libraries: `WiFi`, `HTTPClient`, `Preferences`, `ArduinoJson`, `SPI`, `FS`.
3. Flash, then hold the button **≥ 5 s** at boot to open the captive portal and
   enter the add-on's base URL (e.g. `http://<ha-ip>:5000`) + Wi-Fi profiles.

## Tests without hardware (the "digital twin")

`test/` compiles the **real** parser header with plain g++ on the host:

- `test/test_frame_parser.cpp` — unit + full-frame tests (29 checks):
  delimiter semantics, chunk-boundary independence, EOF flush, the legacy
  `};`-hazard, and a complete 800 × 480 round trip against an independent
  reference packing.
- `test/contract_check.cpp` — CLI: hex stream on stdin → raw panel bytes on
  stdout. The add-on's pytest suite feeds it **real server output** when
  `EPF_CONTRACT_CHECK` is set (cross-language round trip, byte-exact).

Run both with `sh firmware/run-tests.sh` (falls back to Docker `gcc:13` when
no local compiler exists).

### Sketch-level simulation (`sim/`)

The contract tests above pin the *parser*; the simulation goes one level
higher and runs the **whole sketch control flow** on the host:

- `sim/sim_main.cpp` includes the **real `epd7in3e.ino`** and links the
  **real `epd7in3e.cpp` / `epdif.cpp`** — compiled against the mock Arduino
  layer in `sim/arduino/` (String, Serial, WiFi/HTTPClient over **real TCP
  sockets**, Preferences/NVS, ArduinoJson, the sleep/restart API as C++
  exceptions, and a virtual panel that captures the SPI byte stream including
  a simulated BUSY handshake).
- A local HTTP server (harness thread) serves the add-on's wire format:
  `/download` streams the 588 KB hex frame in irregular chunks, `/sleep`
  answers the JSON duration.
- Four scenarios (20 checks): happy path (frame → parser → 192 000 panel
  bytes verified byte-exact, `batteryCap` header, `sleep_duration` ms → s →
  µs wake-up interval), HTTP 500 → one retry, HTTP 202 → wait & retry, and
  low battery → white clear + 24 h sleep without touching the server.

Run with `sh firmware/run-sim.sh`. Note what is still **not** emulated (and
is not emulatable with any existing tool — Espressif's QEMU fork models no
WiFi and no panel; see plans/): the radio, the CPU itself, and the panel's
waveform timing. Those remain the manual L4 tier with the physical frame.

### Fully virtualized E2E: real Immich → add-on server → virtual ESP32

`epf-eink-addon/run-e2e.sh` chains the simulation against the **real**
add-on server with **real Immich credentials** (from the git-ignored
`.env`), entirely on one machine with Docker:

```
real Immich  ←HTTP-  [add-on container :5000]   (e2e-up.sh, test image + python3 app.py)
                          ^
[recording proxy :5001] --|   (e2e-proxy.py: forwards AND records the /download frame)
                          ^
firmware sim (real sketch, scenario 5)  EPF_SIM_SERVER_URL=http://host.docker.internal:5001
```

Because `image_order: random` picks a **different photo per `/download`**, a
pre-fetched "expected" frame could never match — instead the proxy records
the frame the server *actually sent*, the simulation dumps its panel bytes
(`EPF_SIM_DUMP`), and `e2e-check.py` decodes the recorded stream with an
**independent Python implementation** of the wire contract and compares
byte-exactly (192 000 bytes). Scenario 5 also checks `/sleep` 200, the
wake-up interval against the server's `sleep_duration` (±120 s slack — the
value is wall-clock based), and the full 192 000-byte transfer.

First real run (2026-12-11, add-on 2.13.1 server code, Immich album
`eink`): **all green** — and it caught a real bug the local mock server
hid: the sim's ArduinoJson mock mis-parsed `/sleep` payloads whose string
values contain `:` (timestamp fields), so the sketch fell back to 24 h.
Fixed quote-aware; L1 against a live Immich remains the release gate — this
tier proves the *chain*, not Immich's API assumptions.