# Changelog

All notable changes to this project will be documented in this file.

## [2.14.0] - 2026-12-11
### Added — fully virtualized E2E chain: real Immich → add-on server → virtual ESP32 (no add-on runtime change)
- **`run-e2e.sh`** chains the firmware simulation against the **real** add-on server with **real Immich credentials** (git-ignored `.env`) on one Docker-only machine: add-on container (`e2e-up.sh`, test image + `python3 app.py` — the shipped image cannot self-start outside HA) → **recording proxy** (`e2e-proxy.py`, :5001, forwards and records the frame the server actually sent) → firmware sim scenario 5 (`EPF_SIM_SERVER_URL`) → **`e2e-check.py`** decodes the recorded stream with an independent Python implementation of the wire contract and byte-compares it against the sketch's panel dump (`EPF_SIM_DUMP`). Byte-exact cross-implementation proof of the whole chain is necessary because `image_order: random` picks a different photo per `/download`.
- **First real run green** (2026-12-11, album `eink`): `/health` healthy, `/download` 200 (587 998 bytes), 192 000 panel bytes byte-identical, wake-up interval == server `sleep_duration` (±120 s slack, wall-clock based), negative control verified (one flipped byte → `FAIL ... offset`).
- **Caught a real bug** the local mock server hid: the sim's ArduinoJson mock mis-parsed `/sleep` payloads whose **string values contain `:`** (timestamp fields) — the sketch fell back to 24 h sleep. `sim/arduino/ArduinoJson.h` is now a quote-aware flat-object parser (fails cleanly on malformed input).
- E2E scenario skips cleanly without `EPF_SIM_SERVER_URL` (plain `run-sim.sh` stays at 20 checks / 0 failures); with it: 25 checks.
- Harness files tracked: `e2e-up.sh` (credentials via generated `--env-file`, never command-line literals), `e2e-proxy.py`, `e2e-check.py`, `run-e2e.sh`; git-ignored: `.e2e-env`, `.e2e-frame.bin`, `.e2e-panel.bin`, `.e2e-warmup.bin`.
- **L1 (live Immich via `run-live-tests.sh`) remains the release gate** — this tier proves the chain end to end, not Immich's API assumptions.

## [2.13.1] - 2026-12-11
### Added — sketch-level "digital twin" simulation (no add-on runtime change)
- **`firmware/sim/` runs the entire sketch control flow on the host:** `sim_main.cpp` includes the **real `epd7in3e.ino`** and links the real panel driver (`epd7in3e.cpp`, `epdif.cpp`) against a mock Arduino layer (`sim/arduino/`: String/Serial, WiFi+HTTPClient over **real TCP sockets**, NVS, ArduinoJson, sleep/restart as C++ exceptions, and a virtual panel that captures the SPI stream incl. a simulated BUSY handshake).
- A local HTTP server serves the add-on wire format (`/download` 588 KB hex stream in irregular chunks, `/sleep` JSON) — the sketch streams, parses (same parser code as on the device) and "displays" for real.
- **4 scenarios / 20 checks, all green** (Docker `gcc:13`): happy path (192 000 panel bytes byte-exact + `batteryCap` header + `sleep_duration` ms→s→µs wake-up interval), HTTP 500→retry-once, HTTP 202→wait-and-retry, low battery→white clear + 24 h sleep without touching the server. Negative control verified (a wrong expectation makes the harness fail).
- Still **not** emulated (no tool can — Espressif's QEMU fork models no WiFi and no panel): radio, CPU, panel waveform timing → manual L4 tier.
- Housekeeping: `firmware/epdif.h`/`.cpp` includes normalised to canonical `<Arduino.h>`/`<SPI.h>` casing (safe on the ESP32 core; **required** because a lowercase sibling would collide with the mock headers on Windows' case-insensitive filesystems); `run-tests.sh`/`run-sim.sh` export `MSYS_NO_PATHCONV=1` so the Docker fallback works self-contained from Git-Bash.
- Docs rolled forward: `firmware/README.md` (simulation section), `AGENTS.md` layout.

## [2.13.0] - 2026-12-11
### Added — firmware co-location + pinned wire contract (FR-042)
- **The ESP32 frame firmware now lives in this repo** under `firmware/`, migrated from the sibling `Zippo2000/EPF/Arduino` via a history-filtered merge (all six original commits preserved — `git log -- firmware/`). `Zippo2000/EPF` becomes a legacy archive; this directory is the canonical firmware home. No add-on runtime behaviour changed — the add-on serves the identical wire format.
- **Single source of truth for the parser:** the hex-token state machine was extracted from `epd7in3e.ino` into the Arduino-free header `firmware/src/frame_parser.h`. The sketch and the host-side tests compile **the same code**, so what is verified on the host is what runs on the device.
- **Device-side contract tests** (`firmware/test/`, plain g++, run via `firmware/run-tests.sh` with a local compiler or Docker `gcc:13`): delimiter semantics, chunk-boundary independence, EOF flush, the legacy `};`-hazard (non-hex tail → spurious `0x00` — why the server must never emit `};`), and a full 800×480 → 192 000-byte round trip. 29 checks, green.
- **Server-side contract tests** (`epf-eink-addon/tests/test_frame_contract.py`, TC-FR-042): `convert_to_hex_format()` pinned against an independent NumPy reference (nearest-palette index, `>3 → +1` panel-LUT remap, high nibble = even column) and the exact serialization (uppercase hex, `,\n` every 16 tokens, no trailing delimiter, no `};`), incl. the `/download` route end to end.
- **Cross-language "digital twin":** `firmware/test/contract_check.cpp` (CLI: hex stream → raw panel bytes) is fed the **real server output** in the pytest suite when `EPF_CONTRACT_CHECK` points at a compiled binary — byte-exact round trip across both languages. Verified 8/8 with a Docker-built static binary.
- Docs rolled forward: `AGENTS.md` (layout, frame section), `ARCHITECTURE.md` (firmware location + FR-042 invariant), `firmware/README.md` (new: hardware, flashing, full wire-contract reference), EPF-REQ-001 revision 2.13.0 (**42 FRs**).

## [2.12.3] - 2026-12-03
### Fixed / Improved — UI audit gap closure (web-design-guidelines)
- Added `aria-hidden="true"` to the 3 remaining Save-button SVGs (Display, Schedule, Gallery tabs) that were missing it.
- Added a persistent inline error bar (`#saveStatus`, `role="alert" aria-live="assertive"`) for form save failures — visible above the form, scrolls into view, cleared on success.
- `<meta name="theme-color">` now updates dynamically on theme toggle and on page load (dark: `#060a1e`, light: `#f4f6fb`).
- L0: 392 passed / 13 skipped.

## [2.12.2] - 2026-12-02
### Improved — grouped “Next photo” panels on the Dashboard
- The *Original* and *Processed* preview panels are now visually grouped in a single container with a shared **“Next photo”** label, distinguishing them from the standalone *Current photo* card.

## [2.12.1] - 2026-12-02
### Fixed / Improved — UI accessibility & robustness (web-design-guidelines audit)
- **P0 (accessibility):** corner-marking now has a keyboard path (`tabindex`, `role="button"`, `aria-label`) + 4×2 manual pixel inputs as fallback; removed the duplicate `id="notification"` element; added `role="status"` + `aria-live="polite"` to the toast; added `aria-label` to `#cornerPhotoSelect` and `#calibration_photos`; added `aria-hidden="true"` to all 29 decorative inline SVGs.
- **P1 (forms/focus/theme):** range-slider `:focus-visible` ring; `#immich_url` corrected to `type="url"`; Save button now disables + shows spinner during POST (prevents double-submit); `color-scheme: light/dark` + `<meta theme-color>`; `@media (prefers-reduced-motion: reduce)` stops all CSS animations; sidebar tabs deep-link via `?tab=` (restored on load); “Cleanup Old Previews” now asks for confirmation before deleting.
- **P2 (nice-to-have):** lightbox + corner image set explicit `width`/`height` from `naturalWidth/Height` (CLS mitigation); replaced `...` with `…` in 3 JS strings; `autocomplete="off"` on all 14 text/url form inputs; `touch-action: manipulation` + `overscroll-behavior: contain`; `content-visibility: auto` on gallery items.
- All UI text remains English. L0: 392 passed / 13 skipped.

## [2.12.0] - 2026-12-02
### Added — persistent data dir (FR-041): your settings & calibration survive an add-on update / reinstall
- **Root cause of “settings reset on update”:** everything (runtime `config.yaml`, `calibration.json`, previews) lived in the container's **ephemeral** working dir `/app`; the base image declares no volume and the supervisor does not bind-mount `/app`, so an update/reinstall recreated the container from the image and **silently reset every user setting** (most visibly **Frame & Orientation**).
- All persistent state now lives under a **single data root** (`$EPF_DATA_DIR`): `run.sh` **auto-detects** the Home Assistant supervisor's **bind-mounted** add-on data folder (first of a candidate list that is a real mount point), so settings + calibration **survive an update and a reinstall**. In a bare container it falls back to the working dir (back-compat).
- New **`data_dir`** add-on option (set in *Configure*): pins the path explicitly, taking priority over auto-detection — use it if your supervised install mounts the folder somewhere else.
- **Self-heal + backup:** on every settings save / calibration apply the YAML + calibration are copied into `backup/`; on start a missing YAML is restored from that backup; **`GET /settings/backup`** serves a one-click `.tar.gz` of `config.yaml` + `calibration.json` (also linked on the settings page) so a reinstall never loses your settings/calibration.
- **Frame & Orientation (and every other display setting, FR-037)** stay owned by the runtime YAML — not promoted to add-on options — but are now **recovered from the persisted data root**, so they persist across updates without leaving the settings page.
- Verified: a saved `frame_orientation` survives destroying + recreating the container against the same mount; full L0 **392 passed / 13 skipped**.

## [2.11.3] - 2026-12-02
### Fixed (calibration UI, FR-040)
- The per-photo measurement status now reads the server's `usable` flag (the server now sends it per
  photo). A photo that carries only a **non-blocking** warning (e.g. glare behind glass) is shown as
  **“OK – note: …”** in amber, not “Needs attention:” in red — so a successful measurement no longer
  reads like a failure.
- The four card corners you click in the “Mark card corners manually” dialog are now **drawn on the
  photo** as numbered red markers (1–4), so you can see exactly where each corner landed before
  re-measuring.
- Marking the corners on one photo now **applies the same four corners to all photos by default**
  (it is the same framed card); untick “Apply these corners to all photos” to mark only that photo.
  Marking one photo and re-measuring now works end to end on a framed card (verified in a real
  browser against the 3 field photos).

## [2.11.2] - 2026-12-01

### Fixed — calibration works on **real** photos: correct orientation, non-blocking glare, working corner-marking (FR-040)
Field testing on the real Spectra-6 panel (a framed card photographed on a textured wall, 90°
rotated) showed calibration was not producing a usable palette. Three defects are fixed:

- **Orientation key is now brightness-extreme, not checkerboard-frequency.** The 2.11.1 key ranked
  the three checkerboards by spatial frequency, but a real e-paper photo's fine checkerboard loses
  its transitions under the measurement blur and glare, so the frequency ordering was unreliable and
  the colours came back in the wrong cells. The new key uses a rule that holds on **any** panel,
  including non-PURE ones: **the white cell is the brightest and the black cell the darkest solid
  region** — only the correctly-oriented placement satisfies both at once, so it fixes rotation and
  the left-right mirror together, independent of the palette (a CIELAB fit to the PURE reference
  cannot, which is exactly the non-PURE case calibration exists for).
- **Glare is a soft warning, not a hard block.** A cell with a wide spread (a glare spot) used to
  mark the whole photo unusable even when its median colour was still correct; now only
  `overexposed` / `too_dark` / `unexpected` disqualify a photo, so a mildly-glary but otherwise
  good photo still contributes to the median.
- **The manual corner-marking modal now actually renders the photo.** It used a `blob:` object URL
  that fails to load inside the HA ingress panel (showing a broken-image icon and leaving "0 of 4
  corners placed"); it now uses a base64 data URL (always loads) and constrains the height so a
  portrait photo fits the modal.

Verified end to end on the user's three real photos: the auto path now yields a usable palette
(with only `glare` notes, where 2.11.1 gave `auto_failed`/`unexpected`), and the manual path
(4 clicked corners) yields `usable=true` with all six colours in the correct cells.

## [2.11.1] - 2026-12-01

### Fixed — real-panel calibration: correct dark colours + robust orientation (FR-040)
Two defects found on the **real** Spectra-6 panel (the offline suite used the PURE reference
palette, which masked both) are fixed:

- **The measured palette was reported through a broken sRGB inverse.** `_to_srgb` reused the
  sRGB→linear threshold (`0.04045`) instead of the linear→sRGB one (`0.0031305`), so every dark
  channel took the `12.92*c` branch and read ~30 units too bright (a black cell came back as a
  blue-grey). A new `_SRGB_PIECE_INV` constant fixes the round-trip, so the measured palette is
  true sRGB again — the colours the dither actually compares against (FR-038 accuracy).
- **Orientation was being fixed by a CIELAB fit to the built-in PURE reference**, which is
  unreliable for exactly the non-PURE panels calibration is for (it can silently swap two colours).
  The three checkerboards are now drawn at **three distinct spatial frequencies** (black/white
  finest, red/white medium, yellow/blue coarsest) and the measurement **ranks** the 8 corner
  placements by how cleanly they read those in order. This key is colour-independent and in card
  coordinates, so it fixes rotation **and** mirror at once, regardless of the panel's actual
  colours (FR-040). A `test_real_panel_palette_is_usable` regression guards it.
- **Thresholds tuned for a dim, real panel:** reference-white floor `MIN_WHITE` `0.50 → 0.20` and
  the recognition floor `UNRECOGNISED` `25 → 75` CIELAB (a real panel legitimately sits ~50 from
  PURE); both keep over/under-exposure detection for the PURE card. No config/UI change; the
  uncalibrated path (`palette=None`) is byte-identical as before.

## [2.11.0] - 2026-11-30

### Changed — calibration measurement is now geometric (FR-040); fixes the framed-card 400
The calibration **card** and **measurement** are reworked so a photo of the card taken **in a real
frame / behind glass / from an angle** no longer fails:
- **No blind resize to the card size any more.** The card is located **geometrically** in the photo: automatic (best-effort, border-median background subtraction) or from **four marked corners** (manual fallback). A pure-NumPy 8-parameter homography (DLT, least-squares) corrects perspective; each of the six cells is sampled in its homography-mapped central core, so a framed / matted / rotated / perspective card measures correctly.
- **3×3 reference card** (black · white · yellow / red · blue · green in the top two rows, three checkerboards in the bottom row): the checkerboards give **dot gain** and the reference colours give the **palette** in one measurement. Slot 4 is still unused, so the **6-colour invariant** holds.
- **Per-photo status + honest error messages:** every uploaded photo is reported as *usable* or with a plain-English reason (auto-detection failed · overexposed · underexposed · glare · card not recognised · …). If no photo can be read, the settings page offers **"Mark card corners manually"** — click the card’s four corners on the photo and re-measure.
- **Robustness:** the measured palette is the **median** of the usable photos with a per-colour CIELAB outlier pass; a photo is *usable* only when it reads cleanly (no overexposure / underexposure / glare / bad recognition). The palette is reported in **sRGB** (not linear light), so the dither reference colours are correct.
- **HEIF** photos decode through the already-present `pillow-heif`; EXIF orientation is applied; the photo is down-scaled to 1600 px (no upscaling) before measurement.
- **All five build architectures remain supported** (pure NumPy; no OpenCV, no Numba) and there is **no firmware / wire change** (colour codes `{0,1,2,3,5,6}` are untouched).
- **11 new automated tests** (geometry: rotated+framed card, homography corner round-trip, auto-detect on a uniform background, median outlier rejection, over-/underexposure blocking, the route round-trip) + a **field-photos acceptance test** that opens the real 3 photos and runs them through the measurement path (skips in CI where `/shots` is absent). **L0: 388 offline passed (13 auto-skip offline: 8 live + field-photos + optional) + 8 live = 396 cases, all green** (2.11.0, 2026-11-30).

### Note
The **full "measurable → usable" acceptance on the framed card** is the L4 field step: with the card photographed in its wooden frame, use the **manual-corner** path (auto-detection does not see the card when the border is wood + mat). Once the four corners are marked once, the palette is measured and stored like any other calibration.

## [2.10.0] - 2026-11-28

### Added
- **Panel colour calibration — correction table + calibrated dither modes (FR-039, Phase 2).** Builds on Phase 1’s measured palette: the add-on now computes a **per-panel colour-correction table** (a `17³` LUT over the sRGB cube) that pre-corrects the image before the existing Cython ditherer runs, compensating for the panel’s dot gain and the way its ink absorbs light.
  - **NumPy-only, no new Cython:** the correction table is a pure-NumPy port of the upstream Gauss-Newton builder (a `17³` grid forward-passed through the *existing* Cython ditherer to model what the panel shows, inverted to a pre-correction LUT). The hot render adds **only one vectorized LUT pass** (~0.08 s for a full 800×480 frame); the table is **built once per settings key and LRU-cached (≤ 4 entries)** so the cold build (~2.6 s) never repeats and the render stays byte-cheap (PER-004, NFR-011).
  - **Two new dithering methods:** `calibrated_floyd` and `calibrated_atkinson` — the same Floyd/Atkinson ditherers, but the input is pre-corrected through the panel’s table first. A calibrated method with **no measurement or `strength=0` degrades cleanly** to its plain counterpart (the Phase-1 measured-palette path), and the default remains the uncalibrated path (byte-identical, 7.1).
  - **dot gain is now measured, not assumed:** the calibration card’s two checkerboards yield a per-panel **dot gain** (clamped 0.05–0.25, falling back to the 0.13 default when a region is not a clean checker) that feeds the correction model.
  - **Four fine-tuning sliders** (Strength, Chroma, Warmth, Tint) on the settings page drive the table build; each is an **add-on-free runtime-YAML setting** (`calibration.table_params`), so changing one rebuilds (or reuses) the cached table — no add-on restart.
  - **All five build architectures remain supported** (armhf/armv7/aarch64/amd64/i386): the correction is NumPy-only, the ditherers stay Cython, and **no firmware / wire change** (colour codes `{0,1,2,3,5,6}` are untouched).
- **24 new automated tests** in `tests/test_calibration.py` (table shape/range, determinism, Floyd-vs-Atkinson difference, `strength=0` no-op, the LRU keying, the dot-gain clamp/fallback, and the app-level calibrated-method wiring) — **L0 now 381 offline + 12 live = 393 cases, all green** (2.10.0, 2026-11-28).

## [2.9.0] - 2026-11-28

### Added
- **Panel colour calibration — measured palette (FR-038, Phase 1).** A per-panel, opt-in calibration replaces the static, hand-tuned 6-colour reference with one **measured from the user's own panel** — with **no firmware change** and an **unchanged wire format** (colour codes {0,1,2,3,5,6}, slot 4 unused, stay the same; only the per-pixel decision thresholds move).
  - **Additive & byte-identical off:** a new `palette` parameter was added to both Cython ditherers (`cpy.pyx`); with `palette=None` (the default) the pipeline is byte-identical to before. When on, the ditherer compares each pixel against the **measured** 6-colour palette and the repack uses that same palette (both Floyd-Steinberg and Atkinson; the palette is algorithm-independent).
  - **One-shot calibration card:** the settings page can request `POST /calibration/card`; the **next** `/download` poll then returns a single **3×3 card** (six solid colour cells + three checkerboards, 800×480, repacked through the existing hex/repack path) and clears the flag. No firmware, no wire change.
  - **Measure / apply / reset / status routes:** `POST /calibration/measure` (3–8 photos, card detected by its white corners, per-cell median colours, photos **never stored** — SEC-005), `POST /calibration/apply`, `POST /calibration/reset`, `GET /calibration`. The result lives in a per-panel `calibration.json` in the git-ignored `config/` bind-mount and hot-reloads through the watchdog.
  - **Settings card:** a global, source-independent `calibration.on` switch (runtime YAML, **not** an add-on option) plus the calibration actions live in a clearly separated “Panel Colour Calibration” card on the settings page.
  - New `calibration.py` module (port of the upstream measured-palette path, NumPy-only — no Numba, so all five target arches stay supported) and `tests/test_calibration.py` (22 cases: additive byte-identical guard, palette-effective, nibble-space guard, storage round-trip, and the five route contracts).

### Notes for existing installs
- Calibration is **off by default** and changes nothing until you measure and enable it. Nothing migrates; the new `calibration.json` is created only after a successful measure/apply.
- **Phase 2 (FR-039)** — the per-pixel *correction table* (hue/chroma pre-correction + `dot_gain` edge model) and the `calibrated_floyd`/`calibrated_atkinson` dither **modes** — is planned for a follow-up release; it builds on this phase's stored palette + `dot_gain`.

## [2.8.0] - 2026-11-28

### Changed
- **Configuration channels separated (FR-037).** The add-on options (HA config page) now carry only *how to connect*: source selection, credentials/endpoints of all three sources, the built-in-workflow seeds and `log_level` (19 options). The 17 display/behaviour settings (`rotation_angle`, `color_enhance`, `contrast`, `dithering_strength`, `display_mode`, `image_order`, `dithering_method`, `date_overlay`, `frame_orientation`, `frame_flipped`, `gallery_max_count`, `gallery_retention_days`, `wakeup_interval`, `sleep_start_hour/minute`, `sleep_end_hour/minute`) are **no longer add-on options** — the settings page (runtime YAML, hot-reload) is their single editing channel. This removes the confusion of “changed an option, restarted, nothing happened”: after the first start the options were inert for these settings, and they are now out of the schema entirely.

### Notes for existing installs
- Nothing breaks and nothing migrates: your runtime settings file keeps its values. A value that still sits in the options file (from an older version) is simply ignored after the first start — it no longer even appears in the HA config UI.

### Added
- Regression guard for the boundary: `tests/test_options_channel.py` (TC-FR-037) verifies the 19 options are present and typed, the 17 display options are absent from `options:`/`schema:`, both key sets stay identical, and that a legacy env value still seeds the first start (the seed path is unchanged).

## [2.6.10] - 2026-11-28

### Changed
- **`frame_flipped` now rotates only the frame picture, not the web preview.** Field data showed the 2.6.9 behaviour (rotating both) can never make the dashboard and the physical frame agree – a 180°-mounted panel only lets the content move together. The 180° pre-rotation is now applied to the frame buffer (`latest.bmp`) alone; the dashboard previews keep their normal orientation. With “Panel Mounted Upside Down: Yes” the frame reads upright on a 180°-mounted panel **and** matches the dashboard.

## [2.6.9] - 2026-11-28

### Added
- **`frame_flipped` – Panel mounted upside down (180°).** New setting in **Display → Frame & Rotation** (runtime YAML, seeded from the add-on option): rotates both the web previews and the frame picture by 180° for frames whose panel was installed rotated 180°. A POST without the field keeps the stored value, like all other settings.

## [2.6.8] - 2026-11-28

### Fixed
- **Frame picture smeared/stretched on the physical frame (regression from 2.6.6).** The panel is a fixed **800×480** landscape display and the firmware cannot consume a 480×800 buffer – 2.6.6/2.6.7 wrote the picture as 480×800 in portrait mode, which the panel rendered smeared (seen in the field). The frame (BMP / `/download`) now **always** receives the native 800×480 buffer again.
- In portrait mode the viewer-oriented web picture (480×800) is **pre-rotated 90° for the frame** so it reads upright on the portrait-hung panel; the web preview keeps showing it in wall orientation. Verified against the user's 2.6.5 reference photo (the +90° pre-rotation that looked correct).

### Changed
- The frame-orientation help text now explains the 800×480 hardware contract.

## [2.6.7] - 2026-11-28

### Fixed
- **Legacy `rotation_angle` default of 270° no longer rotates portrait pictures sideways.** The old base-project default was seeded into existing runtime configs; with the new orientation-aware pipeline it is now applied verbatim, which turned upright portrait sources on portrait frames on their side (verified with a real-album image: rotation 0° = upright, 270° = sideways). The add-on option default, the env fallback, and the UI “Reset to defaults” now all use 0°.
- **Existing installs:** set **Display → Rotation = 0°** once in the settings UI – the stored value is kept (a save without the field never overwrites it), so the new manifest default does not rewrite it.

### Changed
- The Rotation field now documents that it is an *extra* rotation applied on top of the automatic orientation handling.

## [2.6.6] - 2026-11-28

### Changed
- **Reworked frame orientation handling.** The physical frame orientation (`landscape` or `portrait`) now determines the output dimensions (800×480 vs. 480×800) instead of unconditionally rotating every image. The pipeline auto-rotates a source by 90° only when the source orientation does not match the frame orientation and the source is not square. Square sources are never auto-rotated. The `rotation_angle` setting remains additive for manual fine-tuning.

### Fixed
- **Portrait sources on portrait frames are no longer rotated sideways.** The previous logic always added 90° in portrait mode, which turned portrait-format source images (e.g. the fox test shot) on their side. Now they stay upright.
- **Web previews follow the physical frame shape without CSS rotation.** Dashboard and gallery wall-items use 3:5 boxes for portrait and 5:3 boxes for landscape, displaying the actual frame output directly.

### Technical
- `cpy.pyx`: `load_scaled` accepts `target_width`/`target_height`; `convert_image` and `convert_image_atkinson` use the input image dimensions instead of hard-coded 800×480.
- `app.py`: new helpers `_target_dimensions`, `_source_orientation`, `_needs_auto_rotation`; default `frame_orientation` returned to `landscape`.
- `templates/settings.html`: removed `transform: rotate(...)` for portrait previews/gallery; orientation now only changes the aspect-ratio box.
- Tests: updated TC-FR-034 for orientation-aware auto-rotation and added marker-image cases for portrait/portrait, landscape/landscape, mismatched orientations, square source, and additive user rotation.

## [2.6.5] - 2026-11-28

### Fixed
- **Correct portrait preview rotation direction.** The 2.6.4 release note described restoring `rotate(90deg)`, but that made the Dashboard `processed`/`delivered` previews and the Gallery `.is-wall` items lie sideways relative to the actual wall view. The correct CSS simulation is `rotate(-90deg)`: the 800×480 file already contains content rotated for the portrait-hung panel, so the browser must rotate it back 90° CCW to match what the viewer sees. Updated in `templates/settings.html` for `.preview-img-container.portrait-box img` and `.gallery-item a.is-wall img`.

## [2.6.4] - 2026-11-28

### Fixed
- **Portrait preview rotation matches the actual wall view.** The `object-fit: cover` crop (2.6.3) removed the rotation that replicates what the viewer sees at the wall. Restored the 166.67%-width + rotated approach for `.portrait-box` previews and gallery `.is-wall` items. **Note: the rotation direction was corrected to `rotate(-90deg)` in 2.6.5.**

### Changed
- **Default `frame_orientation` is now `portrait`.** The frame hangs vertical in practice. Affects `app.py` defaults, the template body attribute, the settings select, and the JS reset.

## [2.6.3] - 2026-11-28

### Added
- **114 UI visual/structural validation tests** (`tests/test_ui_visual.py`): DOM structure, CSS custom properties, CSP, ARIA, Lightbox behaviour, Modals, Channel-Badges, JS constants/functions/init, form integrity (one field name per config key), orientation (body data-attr, portrait-box CSS, gallery .is-wall), theme persistence, responsive breakpoints, security headers.
- **2.6.2 workflow slot guard** (in `test_functional.py`): an unchanged nameless legacy slot must not veto a save when all other slots are correctly filled.

### Changed
- Portrait preview: initially switched from `rotate(90deg)` to `object-fit: cover` crop (reverted in 2.6.4 after field verification).

## [2.6.0] - 2026-11-27

### Added
- **Frame orientation setting** (`frame_orientation`: landscape | portrait). When set to portrait, the firmware applies a 90° rotation to the image before dithering, and the web preview shows the wall-oriented view (rotated 90° inside a 3:5 box). The original panel stays landscape in both modes (it shows the source, not the wall).
- **TC-FR-034** in `test_functional.py` covering default value, env override, config round-trip, and the template body attribute.

## [2.5.0] - 2026-11-22

### Added
- **Clicking an image zooms it in place — on the Dashboard and in the Gallery alike.** Thumbnails no
  longer open a new browser tab; they open a lightbox overlay: the image FLIP-zooms out of the
  thumbnail it was clicked on to nearly fullscreen (94vw / 100vh minus the caption), over a blurred
  backdrop, with the shot label as caption. `Esc` closes, `←`/`→` step through the group (a gallery
  card's shots, or the three Dashboard previews), the arrows appear only when the group has more than
  one entry, and a click on the backdrop closes as well. The gallery anchors keep their `href`, so
  they still work with JavaScript off, and `prefers-reduced-motion` collapses the zoom to a jump.

### Tests
- One new functional case in `TestFR026UISettingsImprovements` (the requirement the overlay belongs
  to): the served page carries the overlay, wires all three Dashboard previews and the gallery
  renderer to it, and no longer contains a `target="_blank"`. Functional file **100 → 101**, offline
  suite **205 → 206**, combined **213 → 214**.
- **L0** 206 passed / 8 skipped (28.5 s), **L1** 8/8 against the real Immich and the real ComfyUI
  (27.2 s) and the **L3** production-image smoke (`/health`, `/sleep`, `/download`, and the page
  served through gunicorn carrying the overlay — footer still reports the manifest version, 2026-11-22).
- **On-screen look accepted** by the user on 2026-11-23 — FLIP timing, crossfade, `Esc` / `←` `→` and the
  sub-768 px layout all as specified. The general browser check the older UI passes left open (dark/light,
  CSP, the save-warning dialog) is untouched and still open.

### Docs
- `AGENTS.md`, `ARCHITECTURE.md`, `ANALYSE.md`, `TESTSPEC.md`, the add-on `README.md`, the store
  `README.md`, the ASPICE requirements / test-specification / test-report and `plans/ui-modernisierung.md`
  now describe the overlay and carry the 2.5.0 baseline (offline **206**, live **8**, total **214**).
- `docs/architecture_document.md` (EPF-ARC-001) had frozen at v2.0.0 (2026-04-03); re-baselined on
  2026-11-23: IFC-001 now shows the Immich calls the provider really makes (`POST /api/search/metadata`,
  v3 and paginated — the correction the 14.4 pass promised), the endpoint catalog gained
  `/cleanup-previews`, `/api/gallery-previews` and `/preview-file/<filename>`, the gallery archive and
  its per-shot pruning are described, traceability reaches FR-025…FR-033 and NFR-010, AC-001 is closed
  (the `.so` is compiled at build time), the duplicated C-013…C-018 blocks are marked as intentional,
  and the sections after §13 are back in order.
- New `plans/lightbox.md` (the project convention is one plan file per feature, German) with the design
  decisions and the verification trail; the gallery plan’s older “Hover-Lightbox (Modal)” line now says
  what it was and points here.

## [2.4.3] - 2026-11-20

### Changed
- **The Gallery counts shots, not files.** `gallery_max_count` and `gallery_retention_days` used to
  count **files per pattern** (`original_*`, `processed_*`, `delivered_*` each up to the limit) while
  the Gallery lists, sorts and reports in **shots** — the same setting with two units, so a limit could
  split a generation apart: on a real server a shot kept its original and lost its processed file
  (report §6.3). Both limits now count **whole shots**: the newest `gallery_max_count` shots survive,
  a shot older than `gallery_retention_days` is deleted complete, and a shot's age is the timestamp of
  its newest file — exactly the measure the Gallery sorts by, so pruner and reader finally agree and
  the number you set is the number of cards you see.
- An install that already holds half-pairs from before will lose those files on the next cleanup; that
  is the intended consolidation, and it touches archived shots only. Practical effect at cap *N*: the
  archive now holds at most *N* shots instead of up to *2N* files.
- The settings page labels the field **Max shots** and says a shot is pruned whole; the add-on README
  option text says the same.

### Unchanged
- The **live preview directory** cleanup (`POST /cleanup-previews`) still prunes **per pattern** — that
  directory holds the single live "current photo" slot, not groups, and it is never a gallery entry.
  Files whose name carries no shot id are left alone by gallery pruning.

### Fixed
- **A workflow slot with content but no name is no longer silently dropped.** The slot list is keyed by
  name, so pasting an API graph into an unnamed slot and pressing Save stored nothing — the page just
  said "Settings saved". Saving now refuses it and names the slot. An empty slot stays an empty slot,
  and a POST without workflow fields still keeps the stored list.
- **An emptied field asks before it overwrites.** The form always sends its controls, so clearing a
  field and saving genuinely clears the stored value (a *missing* field keeps it — that rule is
  unchanged, and it is why the date stamp is a select and not a checkbox). That is intended, but it was
  silent; the page now shows a confirmation naming the fields that would go from stored to empty.

### Tests
- Three new gallery cases: the crossed-mtime layout that split a shot in the field (this one **fails
  under the old semantics** — forcing the pruner back to per-pattern turns it red), pruner/reader
  agreement on the cap, and a name without a shot id neither deleted nor counted. Gallery file:
  **24** cases.
- Three new functional cases (97 → **100**): the unnamed-slot-with-content refusal (proven both ways —
  disable the guard and it goes red), unnamed-and-empty stays harmless, and the empty-field overwrite
  pinned together with the warning markup.
- Offline suite **202 → 205** (24.9 s, 8 live cases skipped by design), combined **210 → 213**.

## [2.4.2] - 2026-11-17

### Added
- **A switch for the date stamp.** The Display Settings card on the settings page gained a **Date
  Stamp** select (Enabled / Disabled), and the add-on option `date_overlay` seeds it on first start.
  It is a **global** setting — it belongs to no source, so it lives at the **top level** of the
  runtime YAML next to `image_source` and it governs Immich, ComfyUI-via-HA and ComfyUI-direct the
  same way. Saving applies immediately through the watchdog, no restart. Default is **enabled**, the
  behaviour every previous version had.
- The switch decides whether the pipeline may draw a date, not what it draws: a file without an EXIF
  date — ComfyUI generations, and RAW/DNG files converted by `rawpy` — shows no stamp either way, and
  the field says so on the page.
- `run.sh` forwards the option as `DATE_OVERLAY` (the usual seed channel: options → env → defaults).

### Tests
- Four new cases: the same input processed with the switch on and off must differ (a differential —
  the fixture image is a gradient that dithers to several palette colours, so counting white pixels
  alone proves nothing); the settings page round-trips the switch through the runtime YAML and the
  hot-reload path; a POST that omits the field must not flip it; and the page must show the stored
  state rather than the default. Offline suite: **199** cases.

## [2.4.1] - 2026-11-15

### Fixed
- **A settings field that existed twice silently dropped one of its values.** The settings page is a
  single form, and the "ComfyUI via Home Assistant" and "ComfyUI Direct" cards each rendered their own
  prompt / negative prompt / width / height / seed / max-generations input under the **same** `name`.
  The browser submits both — a `display: none` card is still a submitted card — and Flask keeps the
  first occurrence, so an edit made in the second card never reached the runtime YAML. Observed in the
  field: a seed change from `0` to `-1` saved "successfully" and did nothing, and ComfyUI kept
  replaying the previous image from cache.

### Changed
- Those six settings are rendered **once**, in a shared **ComfyUI — Common Settings** card that appears
  for both ComfyUI sources. The two source cards keep only what is genuinely source-specific
  (`ha_url` / `comfyui_entity_id` versus `comfyui_direct_url` / the workflow slots /
  `comfyui_checkpoint`) and point at the shared card. Field names and YAML keys are unchanged — this
  is a rendering fix, not a schema change.
- The seed field now says what a fixed seed means in practice: an unchanged prompt plus a fixed seed
  makes every run byte-identical, and ComfyUI then answers from cache with the previous file.
- Regression tests: the rendered form must not contain any field name twice (this guard would have
  caught the bug in 2.0.x), the shared block renders each field exactly once, and a direct-source save
  round-trips prompt / dimensions / seed / daily maximum into the runtime YAML.

## [2.4.0] - 2026-11-15

### Added
- **Named ComfyUI workflows with a selection dropdown.** The runtime YAML gained
  `comfyui.workflows` (a list of named entries) and `comfyui.active_workflow`, and the settings page
  now has a dropdown — *(built-in)* plus one entry per named slot — with four collapsible slots
  below it. Choosing a workflow and saving applies immediately: the watchdog rebuilds the provider,
  no restart.
- **Per-workflow settings.** An entry can carry its own API-format graph plus prompt, negative
  prompt, node mapping (`prompt_node`/`prompt_input`, `negative_node`/`negative_input`, `seed_node`)
  and sampling values (`steps`, `cfg`, `sampler`, `scheduler`). An entry value wins over the global
  one; anything left empty keeps the pre-2.4.0 behaviour.
- **Two add-on options seed the list** (`comfyui_workflows`, `comfyui_active_workflow`, both optional
  strings — the option carries a JSON array). As with every other runtime-YAML setting, the settings
  page owns the list from the first save onwards.
- Save-time validation: unique and reasonably short names, at most four form slots, a size cap per
  graph, and **API format only** — ComfyUI's normal save is a UI graph, so pasting one is refused
  with a message naming the export button that produces the right format.

### Changed
- The single `comfyui_workflow_json` field is now documented as the fallback behind the *(built-in)*
  selection; a named workflow wins over it. A graph that carries its own model node still never
  triggers the checkpoint lookup.

### Fixed
- Prompt injection reaches nodes the generic scan could not see. A graph whose text node is not a
  plain `CLIPTextEncode.text` — Qwen-Image's `TextEncodeQwenImage21.prompt`, for instance — ran with
  whatever text was embedded in the graph, because the add-on prompt had nowhere to go. Explicit node
  mapping now delivers it.

### Tests
- Eleven new provider cases and seven new settings-page cases; the live tier gained TC-L09/L10 (the
  built-in graph, a selection round trip, and a real "Save (Export)" graph against a live ComfyUI).
  Offline suite: **192** cases, live tier: **8** cases — both green, 2026-11-15.

## [2.3.2] - 2026-11-15

### Added
- **`comfyui_entity_id` is editable on the settings page.** The `comfyui_ha` card had no field, so that
  source could not be configured from the browser at all. The runtime YAML value wins; the add-on
  option (env) stays the fallback for existing installs.
- **The two configuration channels are labelled in the UI.** Card headers carry a `runtime YAML` /
  `HA option` badge, `immich_api_key`, `ha_api_token` and `log_level` are echoed as read-only status
  rows (they are never written to the YAML), and the page now states the precedence rule out loud:
  add-on options seed the first start, afterwards this page wins and an option change needs a restart.

### Changed
- **The settings form speaks the add-on-option vocabulary**: the field names are now `immich_url`,
  `album_name`, `rotation_angle`, `color_enhance` and `dithering_strength` (they were `url`, `album`,
  `rotation`, `enhanced`, `strength`). The keys written to the runtime YAML are **unchanged** — the
  POST handler tries the canonical name first and still accepts the old short name as a legacy alias,
  so stored configs, bookmarks and existing automation keep working.
- The Reset dialog no longer prefills the album with one developer's album name.

### Tests
- Five new cases in `tests/test_functional.py` (canonical names render, canonical POST, legacy-alias
  POST, secret-status echo, badge/precedence note) and three in `tests/test_providers.py` (entity id
  from config wins, env fallback, factory wiring). Offline suite: **174** cases green.

## [2.3.1] - 2026-11-15

### Added
- **`comfyui_checkpoint`** add-on option (manifest + `run.sh` + settings page): the model checkpoint
  for the built-in ComfyUI-direct workflow.

### Changed
- The built-in workflow no longer hardcodes a checkpoint of one particular server. With
  `comfyui_checkpoint` empty it asks the target server (`/object_info/CheckpointLoaderSimple`, queried
  once per provider instance) and uses the first checkpoint reported; the previously hardcoded name
  stays as the last-resort fallback. A custom workflow JSON keeps its own model node and triggers no
  lookup at all.
- `IMMICH_URL` fallback is empty now instead of a specific LAN address — in line with `HA_URL` and
  `COMFYUI_DIRECT_URL` (`run.sh` already treats it as fatal for the Immich source).
- `.env.example` carries a placeholder album name again.

### Tests
- Four new cases in `tests/test_providers.py`: explicit option wins, auto-detect from a mocked
  `/object_info`, fallback when the server reports nothing, and no lookup when a custom workflow is
  configured. Offline suite: **166** cases green, 5 opt-in live cases green.

## [2.3.0] - 2026-11-15

### Added
- **Gallery limits are first-class add-on options** (milestone M2 of the gallery plan):
  `gallery_max_count` (default **50**) and `gallery_retention_days` (default **7**) in the manifest,
  exported by `run.sh` as `GALLERY_MAX_COUNT` / `GALLERY_RETENTION_DAYS`, and editable on the
  settings page (Configuration → Photo Gallery) — so they hot-reload through the runtime YAML like
  every other display setting. Before this the values were env-only.

### Tests
- Four new cases in `tests/test_gallery_history.py` (`TestGalleryOptions`): manifest defaults, the
  settings-POST round-trip into the runtime YAML (including the hot-reload of the effective limits),
  a form submitted without gallery fields keeps the defaults, and cleanup honours a configured cap.
  Offline suite: **162** cases (158 + 4), all green; the 5 live cases pass against a real Immich.

## [2.2.1] - 2026-09-20

### Fixed
- **Gallery thumbnails broke under Home Assistant ingress.** The gallery API returned
  **absolute** `"/preview-file/<name>.jpg"` URLs. Under ingress the settings page lives at
  `/api/ingress/<token>/`, so the browser resolved those against the HA root — broken images in
  the grid and a 404 when opening an entry. The gallery reader now returns **relative**
  `"./preview-file/<name>.jpg"` URLs, the same convention the rest of the UI already uses, so it
  works both via ingress and when the page is opened directly on port 5000. Test assertion in
  `tests/test_gallery_history.py` adjusted accordingly (no other behaviour changed).

## [2.2.0] - 2026-09-19

### Added
- **Preview gallery now keeps a history.** Each `Prepare` archives timestamped copies
  (`photos/gallery/original_<id>.jpg`, `processed_<id>.jpg`) correlated by the source id
  (Immich/ComfyUI asset id, sanitised; `ts_<…>_<uuid>` fallback). The Gallery tab renders them
  as grouped pairs (Original · E-Paper · [On-frame once delivered]), newest first, and
  `cleanup_gallery()` bounds the archive (default 50 pairs / 7 days). The live single-slot files
  the ESP32 hand-shake relies on (`latest.bmp`, `latest.status`, `latest_*.jpg`) are intentionally
  left untouched, so the delivery protocol is unchanged.
- **Tests:** new `tests/test_gallery_history.py` (shot-id, archiving, grouped reader, pruning,
  live-slot safety, end-to-end prepare).

### Fixed
- **Gallery only ever pruned its first pattern.** `cleanup_old_previews()` used a single `removed`
  counter shared across all patterns, so only the first pattern was capped. Each pattern is now
  capped independently (and the live slot is never a candidate).
- **Stale UI test.** The 2.1.0 SVG redesign had dropped the page's numeric HTML entities, which had
  silently left `test_unicode_symbols_used` red; the Gallery label now uses numeric entities
  (`&#183;`, `&#8212;`) so the "unicode symbol, not emoji" invariant holds again.

### Changed
- `/preview-file/<name>` also resolves from `photos/gallery/` (to serve the archived history).

## [2.1.2] - 2026-09-19

### Fixed
- **Gallery tab always empty.** The gallery route listed preview files with wildcard patterns
  (`latest_original_*.jpg` / `latest_processed_*.jpg` / `latest_delivered_*.jpg`), but the
  pipeline writes them with **fixed** names (`latest_original.jpg`, `latest_processed.jpg`,
  `latest_delivered.jpg`). The wildcards never matched, so the gallery could never show anything.
  The reader now lists the real filenames; after a “Prepare New Photo” the Gallery shows the
  current original + processed (and, once the frame pulls it, delivered) previews. Separate from
  the 2.1.1 script fix — a pre-existing reader/writer naming mismatch, which is why it was already
  empty before the 2.1.x redesign.

## [2.1.1] - 2026-09-19

### Fixed
- **Entire settings page inert (no button responded).** The 2.1.0 redesign left one extra
  closing parenthesis in the accent-colour helper (`--accent-glow` line), which aborted the whole
  `<script>` block at parse time. Once the script fails to compile, **none** of the handlers are
  defined — so every inline `onclick` (tabs, save, prepare, theme toggle, …) threw a
  `ReferenceError` and the UI appeared completely dead. Removed the stray `)`; the block now
  parses and every control works again. No other changes.

## [2.1.0] - 2026-09-19

### Added
- **Apple-grade settings-page redesign** — a frontend/UX release only; no changes to the
  image pipeline, the ESP32 wire contract, or the add-on options schema. The web settings UI
  (`epf-eink-addon/templates/settings.html`) was overhauled with:
  - a consistent **design-token** system (colour, spacing, radii, shadows, type scale),
  - a **three-tab layout** (Overview · Configuration · Gallery),
  - **frosted-glass** ("glassmorphism") surfaces with backdrop blur, and
  - a **dynamic accent colour** that adapts to the light/dark theme.

  Companion planning doc: `plans/ui-modernisierung.md`.

## [2.0.3] - 2026-09-17

### Fixed
- **Settings header now names the configured image source.** The status pill shows e.g.
  `Immich online` / `Immich unreachable` (plus a tooltip) instead of the ambiguous
  `Connected`. The `/health` poll uses GET now and consumes the source name already present in
  the response JSON (the previous HEAD request discarded the body).
- **Footer version & build date are no longer hand-maintained.** The version is taken from the
  add-on manifest's `version:` field (`config.yaml` — single source of truth; optional
  `--build-arg ADDON_VERSION=...` override) and the build date is stamped by the `Dockerfile`
  at image-build time (UTC, `SOURCE_DATE_EPOCH`-compatible). The former hardcoded constants
  (version + the stale `2026-04-03` date) are gone from `app.py`.

### Changed
- **English everywhere in the add-on:** health-indicator UI strings and all `Dockerfile`
  comments translated; the rule is anchored in `AGENTS.md` (“Docs & language split”).
- **Docs alignment** (no code impact): `AGENTS.md` gotchas refreshed after the §14 remediation
  pass, README gains a “Building & Releasing” section, `ANALYSE.md`'s Web-UI section matches the
  new header, and `docs/test_report_aspice.md` is re-counted to the 141-case suite.

## [2.0.2] - 2026-09-18

### Fixed
- **Documentation / implementation drift.** Reconciled the add-on docs with the actually implemented state (no change to the Python/Cython code path):
  - `config.yaml`: `comfyui_seed` default aligned to `-1` (random) and its schema widened to `int(-1,999999999)`, so the long-documented “`-1` = random” default is now legal in the HA UI. Previously the shipped default was `0` (contradicting the README) while the documented `-1` violated the `min 0` schema. Net runtime effect: a fresh install now defaults to a random seed, matching the documented intent.
  - `README.md`: documented the previously undocumented `comfyui_entity_id` option (forwarded to `ai_task.generate_image` as `entity_id`, consumed via the provider’s env read), the `log_level` option, and the three unlisted routes `GET /preview-photo`, `GET /api/gallery-previews`, `GET /preview-file/<filename>`.
  - Clarified that the `{random_element}` prompt variable samples the `{time_of_day}` vocabulary rather than a generic list.

### Changed
- Bumped `BUILD_VERSION` (`app.py`) and the `config.yaml` addon version to `2.0.2` (documentation / configuration consistency release).

## [2.0.1] - 2026-09-17

### Fixed
- **Immich v3 access restored.** Images are fetched via the v3 paged
  `POST /api/search/metadata` (album resolved through `GET /api/albums`, original
  via `GET /api/assets/{id}/original`). The v3 migration landed in an earlier build
  that was *also* tagged `2.0.0`; this is the first release that actually carries it, so
  Home Assistant will now offer the update and rebuild the add-on image from the
  v3-capable source.

### Changed
- Test entrypoint hardened against CRLF line endings: the test image normalizes the entry
  script in-container and invokes it via an explicit `bash /run.sh` (fixes Windows /
  `core.autocrlf=true` checkouts breaking the documented test command).
- Added `.gitattributes` (LF for shell / source / docs / config; binaries marked) and an
  **opt-in live Immich test tier** (`run-live-tests.sh` + `tests/test_live.py`) that verifies
  the real v3 wire contract and the `/download` route end-to-end.
- `AGENTS.md`: documented the "flawless in Home Assistant" goal, an L0âL4 assurance model,
  and a release Definition of Done.


## [2.0.0] - 2026-04-03

### Added
- **Multi-Source Image Support**: Choose between Immich, ComfyUI via Home Assistant, or ComfyUI Direct as image source
- **FR-027 Image Source Selection**: Persistent dropdown to select image source (immich/comfyui_ha/comfyui_direct)
- **FR-028 ComfyUI via Home Assistant Integration**:
  - Generate images using `ai_task.generate_image` HA service
  - Configurable prompt, negative prompt, dimensions, seed
  - Daily generation limit to protect GPU resources
  - Automatic generation tracking and status display
- **FR-029 ComfyUI Direct (Expert Mode)**:
  - Direct connection to ComfyUI server API
  - Custom workflow JSON support
  - Queue management and progress polling
- **FR-030 Prompt Template Variables**: Dynamic prompts with `{time_of_day}`, `{weather}`, `{season}`, `{day_of_week}`, `{month}`, `{random_element}`
- **FR-031 Generation Status API**: New `/api/generation-status` endpoint for tracking ComfyUI generations
- **Provider Architecture**: Clean abstraction layer with `ImageProvider` base class and provider factory

### Changed
- **Major Refactoring**: All image fetching logic moved to provider classes in `providers.py`
- **app.py**: Routes now use `get_active_provider()` instead of hardcoded Immich logic
- **Health Check**: Now source-agnostic, checks whichever provider is active
- **Config Structure**: Added `image_source` top-level key and `comfyui` section
- **Frontend Layout**: Complete redesign with collapsible config section, Current/Next photo panels, preview gallery
- **BUILD_VERSION** updated to `2.0.0`
- **config.yaml version** updated to `2.0.0`

### New Configuration Options
- `image_source`: Select image source (immich|comfyui_ha|comfyui_direct)
- `ha_url`: Home Assistant URL for ComfyUI integration
- `ha_api_token`: HA Long-Lived Access Token
- `comfyui_prompt`: Prompt template for image generation
- `comfyui_negative_prompt`: Negative prompt for exclusion
- `comfyui_width` / `comfyui_height`: Output dimensions
- `comfyui_seed`: Random (-1) or fixed seed
- `comfyui_max_generations`: Daily generation limit
- `comfyui_direct_url`: Direct ComfyUI server URL
- `comfyui_workflow_json`: Custom workflow API JSON

### New Files
- `providers.py`: ImageProvider abstraction with ImmichProvider, ComfyUIHAProvider, ComfyUIDirectProvider

### Modified Files
- `app.py`: Complete refactor to use provider abstraction, +generation status endpoint
- `config.yaml`: Added all ComfyUI options with schema validation
- `run.sh`: Added new environment variable exports
- `templates/settings.html`: Added source selector, ComfyUI config cards, generation status

---

## [1.0.5] - 2026-04-03

### Added
- **FR-025 Health Check Indicator**: Visual Immich connection status in settings header with green/red dot, polling every 60 seconds
- **FR-026 UI Settings Improvements**:
  - "Cleanup Old Previews" button triggering POST `/cleanup-previews`
  - Content-Security-Policy meta tag (default-src 'self', inline styles/scripts)
  - Referrer-Policy meta tag (strict-origin-when-cross-origin)
  - Dynamic copyright year via JavaScript `getFullYear()`
  - Unicode HTML entities replacing emoji for cross-platform compatibility
  - `safeGet()` helper for robust DOM access with null checks
  - Slider output elements with explicit `id` attributes (enhancedValue, contrastValue, strengthValue)
  - Polling intervals defined as named constants (`POLL_INTERVALS`, `NOTIFICATION_DURATION`)
  - Health check polling at 60s interval
  - Error feedback for failed battery and photo status updates
  - Conditional polling (only polls after first successful load)
  - Mobile-responsive improvements: column borders, stacked photo actions

### Changed
- **Reset-to-default behavior**: Now shows notification "Click Save to apply" instead of silently resetting
- **Header layout**: Fixed missing closing `</div>` for battery-status-header; restructured with `.header-right` flex container
- **Form submit**: Uses fetch API with proper error handling; no page reload required
- **BUILD_VERSION** updated to `1.0.5`
- **config.yaml version** updated to `1.0.5`

### Fixed
- Header layout broken due to unclosed div tag
- Reset button didn't provide feedback that Save is still required
- Preview images polling even when no images exist (now conditional on first successful load)
- Auto-refresh errors silently ignored (now shows notification after first successful load)
- Slider value lookup fragile (was using `nextElementSibling`, now uses explicit `id`)
- Magic numbers in JavaScript replaced with named constants

### Tests
- **11 new test cases** added (104 total, up from 93):
  - `TestFR025HealthIndicator`: 3 tests (health element exists, healthy response, degraded response)
  - `TestFR026UISettingsImprovements`: 8 tests (CSP meta tag, referrer meta tag, cleanup button, dynamic copyright, unicode symbols, slider output IDs, polling constants, safeGet helper)
- All 104 tests pass in Docker (debian:bookworm, Python 3.11.2, pytest 7.4.3)

### Modified Files
- `templates/settings.html`: Complete UI overhaul with all 15 improvements
- `tests/test_functional.py`: +11 new test classes/methods for FR-025, FR-026
- `docs/requirements_specification_aspice.md`: v1.2.0 - Added FR-025, FR-026, NFR-010
- `docs/test_specification_aspice.md`: v1.2.0 - Added TC-FR-025, TC-FR-026, TC-NFR-010

---

## [1.0.5] - 2026-04-03

### Added
- **FR-025 Health Check Indicator**: Visual Immich connection status in settings header with green/red dot, polling every 60 seconds
- **FR-026 UI Settings Improvements**:
  - "Cleanup Old Previews" button triggering POST `/cleanup-previews`
  - Content-Security-Policy meta tag (default-src 'self', inline styles/scripts)
  - Referrer-Policy meta tag (strict-origin-when-cross-origin)
  - Dynamic copyright year via JavaScript `getFullYear()`
  - Unicode HTML entities replacing emoji for cross-platform compatibility
  - `safeGet()` helper for robust DOM access with null checks
  - Slider output elements with explicit `id` attributes (enhancedValue, contrastValue, strengthValue)
  - Polling intervals defined as named constants (`POLL_INTERVALS`, `NOTIFICATION_DURATION`)
  - Health check polling at 60s interval
  - Error feedback for failed battery and photo status updates
  - Conditional polling (only polls after first successful load)
  - Mobile-responsive improvements: column borders, stacked photo actions

### Changed
- **Reset-to-default behavior**: Now shows notification "Click Save to apply" instead of silently resetting
- **Header layout**: Fixed missing closing `</div>` for battery-status-header; restructured with `.header-right` flex container
- **Form submit**: Uses fetch API with proper error handling; no page reload required
- **BUILD_VERSION** updated to `1.0.5`
- **config.yaml version** updated to `1.0.5`

### Fixed
- Header layout broken due to unclosed div tag
- Reset button didn't provide feedback that Save is still required
- Preview images polling even when no images exist (now conditional on first successful load)
- Auto-refresh errors silently ignored (now shows notification after first successful load)
- Slider value lookup fragile (was using `nextElementSibling`, now uses explicit `id`)
- Magic numbers in JavaScript replaced with named constants

### Tests
- **11 new test cases** added (104 total, up from 93):
  - `TestFR025HealthIndicator`: 3 tests (health element exists, healthy response, degraded response)
  - `TestFR026UISettingsImprovements`: 8 tests (CSP meta tag, referrer meta tag, cleanup button, dynamic copyright, unicode symbols, slider output IDs, polling constants, safeGet helper)
- All 104 tests pass in Docker (debian:bookworm, Python 3.11.2, pytest 7.4.3)

### Modified Files
- `templates/settings.html`: Complete UI overhaul with all 15 improvements
- `tests/test_functional.py`: +11 new test classes/methods for FR-025, FR-026
- `docs/requirements_specification_aspice.md`: v1.2.0 - Added FR-025, FR-026, NFR-010
- `docs/test_specification_aspice.md`: v1.2.0 - Added TC-FR-025, TC-FR-026, TC-NFR-010

---

## [1.0.4] - 2026-04-03

### Added
- **FR-024 Preview Cleanup**: New `cleanup_old_previews()` function with dual eviction strategy:
  - Age-based: Removes preview files older than 7 days
  - Count-based: Removes oldest files when more than 50 match a pattern
  - Protects current preview files (`latest_original.jpg`, `latest_processed.jpg`, `latest.bmp`)
- **New endpoint** `POST /cleanup-previews`: Triggers manual cleanup, returns count of removed files
- **FR-023 (updated) Graceful NTP Shutdown**: `_ntp_stop_event` (threading.Event) and `stop_ntp_sync()` function for clean thread termination. NTP loop now uses `event.wait()` instead of blocking `time.sleep()` for immediate response to stop signals

### Changed
- **Full Type Hints**: Added `from __future__ import annotations` and comprehensive Python type annotations throughout `app.py`:
  - All function signatures (parameters + return types)
  - All global variables (`BUILD_TIMESTAMP: str`, `last_battery_voltage: float`, etc.)
  - All class attributes (`ConfigFileHandler.config_path: str`, etc.)
  - Imports: `Optional, Dict, Any, Set, Tuple, Callable, List` from `typing`
- **UI/Schema Alignment**: `color_enhance` slider `max` attribute changed from `2.0` to `3.0` in `settings.html` to match config.yaml schema (resolves OI-003, OI-004)
- **BUILD_VERSION** updated to `1.0.4`
- **Import cleanup**: `from shutil import copy2` moved to top-level imports (was previously imported inside route handlers)
- **Import added**: `import glob as glob_module` for preview cleanup file matching

### Fixed
- Duplicate `from shutil import copy2` import removed
- `headers` dict type safety: `api_key` now defaults to empty string instead of `None`

### Documentation Updates
- `docs/architecture_document.md` → v1.1.0:
  - AC-005 (NTP shutdown) marked RESOLVED
  - AC-006 (preview cleanup) marked RESOLVED
  - AC-007 (type hints) added and marked RESOLVED
  - New Section 15: Design Decisions D-009 through D-012
- `docs/requirements_specification_aspice.md` → v1.1.0:
  - Added FR-024 (Preview Cleanup)
  - Added NFR-009 (Type Annotations)
  - OI-003, OI-004, OI-005 marked RESOLVED
  - Updated traceability matrix
- `docs/test_specification_aspice.md` → v1.1.0:
  - Added TC-FR-024 (Preview Cleanup test cases)
  - Added TC-NFR-009 (Type Annotations inspection)
  - Updated test traceability matrix
- `docs/test_report_aspice.md` → v1.1.0:
  - Updated to 93 tests, 100% pass rate, 14.75s execution time

### Tests
- **15 new test cases** added (93 total, up from 78):
  - `TestFR023NTPShutdown`: 3 tests (stop event, stop function, event set/clear)
  - `TestFR024PreviewCleanup`: 8 tests (function exists, returns int, removes old files, keeps recent files, protects current previews, count limit, endpoint exists, endpoint returns success)
  - `TestNFR009TypeAnnotations`: 4 tests (future annotations import, typing module imported, function annotations, global variable annotations)
- All 93 tests pass in Docker (debian:bookworm, Python 3.11.2, pytest 7.4.3)

### Modified Files
- `app.py`: Type hints, cleanup function, NTP graceful shutdown, import cleanup, version bump
- `templates/settings.html`: color_enhance slider max 2.0 → 3.0
- `tests/test_functional.py`: +11 new test classes/methods
- `tests/test_nonfunctional.py`: +4 new test methods for NFR-009
- `docs/architecture_document.md`: v1.1.0 updates
- `docs/requirements_specification_aspice.md`: v1.1.0 updates
- `docs/test_specification_aspice.md`: v1.1.0 updates
- `docs/test_report_aspice.md`: v1.1.0 with new test results

---

## [1.0.3] - 2026-04-03

### Changed
- **FR-018 Battery Status**: Removed 90000-second expiry for battery readings. The last known battery value is now retained indefinitely and displayed with a timestamp showing when the reading was taken (date + time). This ensures users can always see the last reported battery status, even if the ESP32 hasn't reported in a while.

### Modified Files
- `app.py`: Removed timeout logic in `/api/battery-status` and settings route; added `formatted_timestamp` field to API response
- `templates/settings.html`: Added timestamp display below battery percentage/voltage in header; updated JavaScript to refresh timestamp on polling

---

## [1.0.1] - 2025-11-07

### Modified Files
1. `app_modified.py` (original: `app.py`)
2. `settings_modified.html` (original: `settings.html`)

### Changes in app.py

#### New Routes
1. **`/prepare-photo` (POST)**
   - Manually fetch and prepare a photo from Immich
   - Saves the photo as:
     - `/photos/latest.bmp` (for ESP32)
     - `/photos/latest_preview.jpg` (for web preview)
     - `/photos/latest.status` (status: `'new'` or `'delivered'`)
   - Marks the photo as `'new'` (not yet delivered)

2. **`/preview-photo` (GET)**
   - Serves the preview photo (JPEG) for the web interface
   - Independent of delivery status

3. **`/preview-status` (GET)**
   - Returns the current photo status as JSON
   - Contains: `exists`, `status`, `timestamp`, `formatted_time`

#### Modified Route
- **`/download` (GET)** — Completely revised
  - Checks if a prepared photo with status `'new'` exists
  - If YES: Serves the prepared photo, changes status to `'delivered'`
  - If NO: Fetches a new photo from Immich, processes it, saves it with status `'delivered'` and serves it

#### How It Works

**Scenario 1: Manual button pressed**
- `/prepare-photo` creates a photo with status `'new'`
- ESP32 wakes up → `/download` finds status `'new'`
- Photo is delivered, status → `'delivered'`
- Preview remains visible in the web interface

**Scenario 2: No manual photo**
- ESP32 wakes up → `/download` finds no `'new'` photo
- Automatic fetch and processing
- Photo is delivered AND saved as preview
- Status → `'delivered'`

### Changes in settings.html

#### New Components
1. **Photo Preview Card**
   - Shows preview of the last prepared photo
   - Status badge: "Ready to deliver" or "Already delivered"
   - Timestamp of photo preparation
   - Button: "Prepare New Photo"
   - Placeholder when no photo is available

2. **CSS Extensions**
   - `.prepare-photo-btn` (gradient button with hover effects)
   - `.preview-container`
   - `#photoPreview` styling

3. **JavaScript Functions**
   - `updatePhotoStatus()` — Refreshes photo status from the server
   - `prepareNewPhoto()` — Triggers manual photo fetch
   - Auto-update every 30 seconds
   - Runs on page load

### File Structure

New files in `/photos/`:
- `latest.bmp` — Prepared photo for ESP32 (BMP format)
- `latest_preview.jpg` — Preview for web interface (JPEG format)
- `latest.status` — Text file with `'new'` or `'delivered'`

---

## [1.0.0] - 2025-10-29

### Added
- Initial release of EPF E-Ink Add-on
- Immich integration for photo fetching
- Image processing for E-Ink displays
- 7-color dithering support
- Battery monitoring endpoint
- Configurable sleep duration
- Image rotation support
- Color enhancement options
- Contrast adjustment
- Multi-architecture support (armhf, armv7, aarch64, amd64, i386)

### Features
- Flask-based web server
- REST API for ESP32 communication
- Automatic image optimization for E-Ink
- Configuration via Home Assistant UI
- Centralized logging in HA Supervisor

### Known Issues
- Cython optimization pending (Phase 3)
- Performance testing on ARM devices pending (Phase 6)

## [Unreleased]

### Planned
- Advanced dithering algorithms
- Multiple album support
- Scheduling features
- Image filters
- Statistics dashboard
- Battery level visualization
