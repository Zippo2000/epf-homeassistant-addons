# Software Test Specification (ASPICE SWE.4 / SWE.5)

**Project:** EPF Home Assistant Add-ons Repository  
**Document ID:** EPF-TST-001  
**Version:** 2.8.0  
**Date:** 2026-11-28  
**Baseline:** Repository commit (main branch, working basis for **v2.8.0**; previous baseline v2.7.1)  
**Status:** Issued — **TC-FR-037** added for **FR-037 (Configuration Channel Separation)** and **TC-IFR-004** re-worded to the 19-field schema (2.8.0); suite counts re-baselined below after the 2.8.0 run. **Revision 2.9.0 (2026-11-28):** adds **TC-FR-038**, **TC-FR-039**, **TC-IFR-006**, **TC-NFR-011**, **TC-SEC-005**, **TC-PER-004** for the **Panel Colour Calibration** feature (FR-038/039, IFR-006, NFR-011, SEC-005, PER-004). **Revision 2.10.0 (2026-11-28):** **Phase 2 (FR-039 correction table + `calibrated_*` dither modes) is now implemented and executed** in `tests/test_calibration.py` (32 cases, green 2026-11-28); **NFR-011 / PER-004** (table-build memory/time) remain an *Analysis* case (partially exercised via the TC-FR-039 cold-build timing bound). The catalogue has **40 FR / 11 NFR / 6 IFR / 5 SEC / 4 PER** and **72** cases. **Revision 2.11.0 (2026-11-30):** adds **TC-FR-040** for **FR-040 (Geometric Calibration Measurement)** — a framed / matted / rotated / perspective card is located by its corners (auto or manual) and measured without the old blind-resize 400; `tests/test_calibration.py` now carries 40 cases (green 2026-11-30). **Revision 2.11.1 (2026-12-01):** the **non-PURE-panel regression** (`test_real_panel_palette_is_usable`) is added to **TC-FR-040** — a wall-framed card with a ≈50-CIELAB panel palette measures usable with the right palette, orientation fixed by the **colour-independent checkerboard-frequency key** and the **linear→sRGB inverse** corrected (dark channels no longer read as lifted midtones); `tests/test_calibration.py` carries 41 cases (green 2026-12-01, full L0 389 passed / 13 skipped). **Revision 2.11.2 (2026-12-01):** the orientation mechanism in **TC-FR-040** is corrected to a **palette-agnostic brightness-extreme key** (the white cell is the brightest and the black cell the darkest solid region — only the correct placement satisfies both), superseding the 2.11.1 checkerboard-frequency key which breaks under a real e-paper photo's measurement blur; a 90°-rotated non-PURE-panel regression (`test_rotated_nonpure_panel_orientation`) is added; **glare becomes a non-blocking warning** (only `overexposed`/`too_dark`/`unexpected` disqualify a photo); `tests/test_calibration.py` carries 42 cases (green 2026-12-01, full L0 390 passed / 13 skipped). **Revision 2.11.3 (2026-12-02):** **UX refinements to TC-FR-040** — the per-photo `usable` flag is surfaced correctly (a glare-only photo shows “OK – note”, not “Needs attention”), the four clicked card corners are drawn as numbered markers, and marking corners on one photo applies them to all photos by default (opt-out checkbox); no new cases, `tests/test_calibration.py` still 42 cases (full L0 390 passed / 13 skipped, green 2026-12-02). **Revision 2.12.0 (2026-12-02):** adds **TC-FR-041** for **FR-041 (Persistent Data Directory)** — all state lives under one `EPF_DATA_DIR` auto-detected from the HA supervisor bind-mount (or the new `data_dir` option) so it survives an update/reinstall; a `backup/` self-heal + `GET /settings/backup` (.tar.gz) round it out; `tests/test_options_channel.py` gains `TestPersistentDataDir` (full L0 392 passed / 13 skipped, green 2026-12-02). **Revision 2.13.0 (2026-12-11):** adds **TC-FR-042** for **FR-042 (Frame Firmware Co-location & Wire-Contract Pinning)** — the ESP32 firmware migrated from `Zippo2000/EPF/Arduino` into `firmware/` (history preserved), its parser extracted into the Arduino-free `firmware/src/frame_parser.h` (single copy, compiled by sketch *and* host tests), and the wire contract pinned from both sides (`firmware/test/` 29 checks + `tests/test_frame_contract.py` 8 cases incl. a cross-language round trip). The catalogue has **42 FRs**; the suite grows by 8 offline cases.

> **Revision 2.3.0 (2026-11-15):** adds **TC-FR-032** (21 automated cases, `tests/test_gallery_history.py`)
> against the new **FR-032**. The pre-existing "Not Executed" statuses in the matrix are the v2.0.0
> baseline; actual results are recorded in EPF-RPT-001 (re-baselined for 2.3.0).
>
> **Revision 2.3.2 (2026-11-15):** **TC-FR-021** (web settings UI) gains steps for the settings-form
> vocabulary (form name == add-on option name, legacy short names accepted as alias), the channel
> labels, the read-only secret/log-level echo and the new `comfyui_entity_id` field — **7 automated
> cases**, status set to Executed — Passed. Results in EPF-RPT-001 (re-baselined for 2.3.2).  
>
> **Revision 2.4.0 (2026-11-15):** adds **TC-FR-033** for **FR-033 (Named ComfyUI Workflow
> Selection)**: 18 automated cases (11 provider + 7 settings-page) in the offline tier, plus three live
> cases (TC-L09/L10/L10b) that run a real generation through the selection on the reference server.
> Status "Executed — Passed". Results in EPF-RPT-001 (re-baselined for 2.4.0).
>
> **Revision 2.4.1 (2026-11-15):** **TC-FR-021** gains three automated cases for a settings-form
> regression found in field use: the single settings form rendered six ComfyUI fields twice (both
> cards are submitted, Flask keeps the first), so an edit in the second card was silently dropped.
> The form must now contain no duplicate field name, the shared ComfyUI block must render each field
> exactly once, and a direct-source save must round-trip prompt / dimensions / seed / daily maximum
> into the runtime YAML — **10 automated cases**, status "Executed — Passed". This is a test-object
> extension, the requirement itself is unchanged. Results in EPF-RPT-001 (re-baselined for 2.4.1).
>
> **Revision 2.4.2 (2026-11-17):** **TC-FR-010-EXIF** gains four automated cases for the new global
> **date-stamp switch** (`date_overlay`): the on/off differential on the same input, the settings-page
> round trip through the runtime YAML and the hot-reload path, a partial POST that must not flip the
> switch, and the page showing the stored state — **6 automated cases**, status "Executed — Passed".
> FR-010 itself was re-worded in EPF-REQ-001 for the switch. Results in EPF-RPT-001 (re-baselined for
> 2.4.2).
>
> **Revision 2.4.3 (2026-11-20):** **TC-FR-032** is extended by three automated cases and re-worded,
> because **FR-032** changed: gallery pruning counts whole **shots** now (the live finding of
> EPF-RPT-001 §6.3 — pruning per pattern could leave a shot with only its original or only its
> processed file). New cases: a cross-mtime layout in which per-pattern pruning would split a shot
> (the exact live observation), the pruner/reader agreement on the cap, and a name without a shot id
> being left alone. **TC-FR-024** (the live preview directory, single slot rather than a group) keeps
> its per-pattern wording and is deliberately different. **24 automated cases**, status
> "Executed — Passed". Results in EPF-RPT-001 (re-baselined for 2.4.3).
>
> **Revision 2.4.3b (2026-11-20):** **traceability completed** — five test cases
> **TC-FR-027 … TC-FR-031** for the provider-layer requirements FR-027 … FR-031, which had had no
> case of their own since v1.2.0. The tests themselves already existed and already ran in the offline
> tier; what was missing was the documented case — exactly the kind of drift the v1.2.0 note warned
> about. Each new case names the existing pytest nodes (factory, HA provider, direct provider, prompt
> variables, tracker + status endpoint), so the matrix now names all **55** requirements and §5.1
> reads **55 / 60 / 55 — 100 %**. No test changed; §5.2 moves with the new rows.

**Parent Document:** EPF-REQ-001 (Requirements Specification)

---

## 1. Introduction

### 1.1 Purpose
This document specifies the software test cases for verifying the EPF (E-Paper Photo Frame) Home Assistant Add-on in accordance with ASPICE processes SWE.4 (Software Unit Verification) and SWE.5 (Software Integration and Integration Test). Each test case is traceable to one or more requirements defined in EPF-REQ-001.

### 1.2 Scope
The scope encompasses all functional, non-functional, interface, security, and performance requirements for the `epf-eink-addon`. This includes:
- 39 Functional Requirements (FR-001 to FR-039)
- 11 Non-Functional Requirements (NFR-001 to NFR-011)
- 6 Interface Requirements (IFR-001 to IFR-006)
- 5 Security Requirements (SEC-001 to SEC-005)
- 4 Performance Requirements (PER-001 to PER-004)

### 1.3 References
- ASPICE v3.1 Process Reference Model
- EPF-REQ-001: Requirements Specification
- Home Assistant Add-on Specification v1.0
- Immich API v1.x
- Waveshare 7.3inch E-Paper (6-color) Datasheet

### 1.4 Terminology and Abbreviations

| Term | Definition |
|------|-----------|
| TC | Test Case |
| SUT | System Under Test |
| PASS | Test passed successfully |
| FAIL | Test failed |
| N/A | Not applicable |
| EPF | E-Paper Photo Frame |
| HA | Home Assistant |

---

## 2. Test Environment

### 2.1 Test Architecture (Mock-Based)

All tests run in an isolated Docker container without requiring Home Assistant or a real Immich server. External dependencies are simulated using `unittest.mock` and `responses` libraries.

```
┌─────────────────────────────────────────────────┐
│              Test Container                      │
│  ┌───────────────────────────────────────────┐  │
│  │           pytest Test Runner              │  │
│  │  ┌─────────────────────────────────────┐  │  │
│  │  │     Mock Immich API (responses)     │  │  │
│  │  │     Mock HA Supervisor (mock)       │  │  │
│  │  │     Mock ESP32 Client (test client) │  │  │
│  │  │     Mock NTP (mock)                 │  │  │
│  │  │     Mock Filesystem (tmp_path)      │  │  │
│  │  └─────────────────────────────────────┘  │  │
│  │                    ↓                       │  │
│  │         Flask Test Client                  │  │
│  │                    ↓                       │  │
│  │         EPF Add-on (app.py)                │  │
│  │                    ↓                       │  │
│  │         Cython Module (cpy.so)             │  │
│  └───────────────────────────────────────────┘  │
└─────────────────────────────────────────────────┘
```

### 2.1 Hardware Requirements

| Component | Specification |
|-----------|--------------|
| Host Machine | x86_64 or ARM64, 4 GB RAM minimum |
| Docker | 20.10+ for test container execution |

### 2.2 Software Requirements

| Component | Version |
|-----------|---------|
| Docker | 20.10+ |
| Python | 3.11+ (inside container) |
| pytest | 7.0+ |
| responses | 0.23+ (HTTP mocking) |
| Flask Test Client | Built-in |
| Cython Module | Compiled in container build |
| Debian Bookworm | Base image for container |

### 2.3 Mock Services

| Mock Service | Purpose | Implementation |
|-------------|---------|---------------|
| Mock Immich API | Simulates album/asset/ping endpoints | `responses` library |
| Mock HA Supervisor | Simulates bashio env vars | `os.environ` + `unittest.mock` |
| Mock Filesystem | Isolates file operations | `pytest.tmp_path` |
| Mock NTP | Prevents real network calls | `unittest.mock.patch` |
| Mock ESP32 Client | Simulates device requests | Flask Test Client |
| Mock Cython | Fallback if cpy.so unavailable | `unittest.mock.MagicMock` |

### 2.4 Test Data

| Data Type | Description | Source |
|-----------|------------|--------|
| Test JPEG | 800x600 RGB test image | Generated via Pillow |
| Test Albums | 3 mock albums with varying asset counts | `responses` mock |
| Test Assets | Mock asset metadata with EXIF info | `responses` mock |
| Test Config | YAML configuration for test runs | `tmp_path` fixture |

---

## 3. Test Cases

### 3.1 Functional Requirements Test Cases

#### TC-FR-001: Immich Album Retrieval

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-001 |
| **Requirement** | FR-001 |
| **Title** | Verify album list retrieval from Immich |
| **Priority** | High |
| **Preconditions** | SUT is running; Immich server is accessible; valid API key configured |
| **Test Input** | GET request to `/api/albums` with `x-api-key` header |
| **Test Steps** | 1. Configure valid Immich URL and API key in SUT<br>2. Trigger album retrieval via `/download` or `/prepare-photo` endpoint<br>3. Capture HTTP request sent to Immich<br>4. Verify response contains JSON array of albums |
| **Expected Result** | SUT successfully retrieves album list from Immich; HTTP request includes `x-api-key` header; response is valid JSON array |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-002: Album Asset Retrieval

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-002 |
| **Requirement** | FR-002 |
| **Title** | Verify asset retrieval from selected album |
| **Priority** | High |
| **Preconditions** | Album name configured; Immich server accessible; album contains assets |
| **Test Input** | Album ID matching configured `album_name` |
| **Test Steps** | 1. Configure `album_name` to match an existing Immich album<br>2. Trigger image fetch via `/download` endpoint<br>3. Verify SUT calls `/api/albums/{album_id}`<br>4. Verify response contains assets array |
| **Expected Result** | SUT retrieves all assets from the configured album; assets array is non-empty for albums with content |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-003: Image Selection Strategy

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-003 |
| **Requirement** | FR-003 |
| **Title** | Verify image selection based on configured order |
| **Priority** | High |
| **Preconditions** | Album with 5+ images; tracking.txt exists or is empty |
| **Test Input** | `image_order` set to `random` and `newest` (separate runs) |
| **Test Steps** | 1. Set `image_order` to `random`<br>2. Fetch 3 images via `/download`<br>3. Verify selected images are different and marked as shown<br>4. Reset tracking file<br>5. Set `image_order` to `newest`<br>6. Fetch 3 images<br>7. Verify images are selected by EXIF date (newest first)<br>8. Continue fetching until all images shown<br>9. Verify tracking file resets automatically |
| **Expected Result** | Random mode selects different unseen images; Newest mode selects by descending EXIF date; After all images shown, tracking file resets and cycle restarts |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-004: Image Download

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-004 |
| **Requirement** | FR-004 |
| **Title** | Verify original image download from Immich |
| **Priority** | High |
| **Preconditions** | Valid asset ID available; Immich server accessible |
| **Test Input** | Asset ID from album |
| **Test Steps** | 1. Select an asset from the album<br>2. Verify SUT calls `/api/assets/{asset_id}/original`<br>3. Verify response contains binary image data<br>4. Verify downloaded file is valid image format |
| **Expected Result** | SUT downloads original image successfully; binary data is valid and matches source file size |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-005: RAW/DNG/HEIC Conversion

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-005-RAW |
| **Requirement** | FR-005 |
| **Title** | Verify RAW format conversion to RGB |
| **Priority** | High |
| **Preconditions** | Test RAW files (.dng, .arw, .cr2, .nef) available |
| **Test Input** | RAW image file |
| **Test Steps** | 1. Upload a RAW (.dng) file to Immich test album<br>2. Trigger download and processing<br>3. Verify `convert_raw_or_dng_to_jpg` is called<br>4. Verify output is PIL Image in RGB mode<br>5. Verify camera white balance is applied |
| **Expected Result** | RAW file is converted to RGB PIL Image; white balance is applied correctly; no errors during conversion |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-005-HEIC |
| **Requirement** | FR-005 |
| **Title** | Verify HEIC format conversion to RGB |
| **Priority** | High |
| **Preconditions** | Test HEIC file available |
| **Test Input** | HEIC image file |
| **Test Steps** | 1. Upload a HEIC file to Immich test album<br>2. Trigger download and processing<br>3. Verify `convert_heic_to_jpg` is called<br>4. Verify output is PIL Image in RGB mode |
| **Expected Result** | HEIC file is converted to RGB PIL Image using pillow-heif; no errors during conversion |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-005-STD |
| **Requirement** | FR-005 |
| **Title** | Verify standard format handling (JPEG, BMP) |
| **Priority** | High |
| **Preconditions** | Test JPEG and BMP files available |
| **Test Input** | JPEG and BMP image files |
| **Test Steps** | 1. Upload a JPEG file to Immich test album<br>2. Trigger download and processing<br>3. Verify file is opened directly without conversion<br>4. Verify output is PIL Image in RGB mode<br>5. Repeat steps 1-4 with BMP file |
| **Expected Result** | Standard formats are opened directly; output is PIL Image in RGB mode; no conversion errors |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-006: Image Scaling and Rotation

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-006 |
| **Requirement** | FR-006 |
| **Title** | Verify image scaling and rotation to E-Ink dimensions |
| **Priority** | High |
| **Preconditions** | Valid image loaded; Cython module compiled |
| **Test Input** | Rotation angles: 0, 90, 180, 270; Display modes: fit, fill |
| **Test Steps** | 1. Load test image (any size)<br>2. Set rotation to 0, display mode to `fit`<br>3. Process image via `cpy.load_scaled`<br>4. Verify output is 800x480 pixels<br>5. Repeat for rotation 90, 180, 270<br>6. Set display mode to `fill`<br>7. Verify output is 800x480 with cropping<br>8. Verify EXIF auto-transpose is applied |
| **Expected Result** | Output image is exactly 800x480 pixels; rotation is applied correctly; `fit` mode adds white letterbox; `fill` mode crops to fill; EXIF orientation is respected |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-007: Color Enhancement

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-007 |
| **Requirement** | FR-007 |
| **Title** | Verify color and contrast enhancement |
| **Priority** | Medium |
| **Preconditions** | Scaled image available |
| **Test Input** | Color factor: 0.0, 1.0, 2.0; Contrast factor: 0.0, 1.0, 2.0 |
| **Test Steps** | 1. Load scaled 800x480 image<br>2. Apply color_enhance=1.0, contrast=1.0 (neutral)<br>3. Verify image is unchanged<br>4. Apply color_enhance=2.0<br>5. Verify color saturation increased<br>6. Apply contrast=2.0<br>7. Verify contrast increased<br>8. Apply color_enhance=0.0<br>9. Verify image is grayscale |
| **Expected Result** | Enhancement factors are applied correctly using PIL ImageEnhance; neutral values (1.0) produce no change; extreme values produce expected effects |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-008: Dithering (Floyd-Steinberg)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-008 |
| **Requirement** | FR-008 |
| **Title** | Verify Floyd-Steinberg dithering |
| **Priority** | High |
| **Preconditions** | Enhanced image available; Cython module compiled |
| **Test Input** | Dithering strength: 0.0, 0.5, 1.0 |
| **Test Steps** | 1. Load enhanced 800x480 image<br>2. Set dithering method to `floyd-steinberg`<br>3. Set dithering strength to 1.0<br>4. Process via `cpy.convert_image`<br>5. Verify output is numpy array of shape (800, 480, 3)<br>6. Verify all pixel values are in 6-color palette<br>7. Repeat with strength 0.5 and 0.0<br>8. Verify dithering effect decreases with strength |
| **Expected Result** | Output is RGB numpy array (800x480x3); all pixels use only 6 E-Ink colors (Black, White, Yellow, Red, Blue, Green); error diffusion is visible at strength 1.0; no dithering at strength 0.0 |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-009: Dithering (Atkinson)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-009 |
| **Requirement** | FR-009 |
| **Title** | Verify Atkinson dithering |
| **Priority** | High |
| **Preconditions** | Enhanced image available; Cython module compiled |
| **Test Input** | Dithering strength: 0.0, 0.5, 1.0 |
| **Test Steps** | 1. Load enhanced 800x480 image<br>2. Set dithering method to `atkinson`<br>3. Set dithering strength to 1.0<br>4. Process via `cpy.convert_image_atkinson`<br>5. Verify output is numpy array of shape (800, 480, 3)<br>6. Verify error is multiplied by 0.75 and distributed to 6 neighbors at 1/8 each<br>7. Verify all pixel values are in 6-color palette<br>8. Repeat with strength 0.5 and 0.0 |
| **Expected Result** | Output is RGB numpy array (800x480x3); Atkinson error diffusion pattern is applied; all pixels use only 6 E-Ink colors; dithering strength modulates effect |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-010: Date Overlay

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-010-EXIF |
| **Requirement** | FR-010 |
| **Title** | Verify EXIF date overlay on processed image |
| **Priority** | Medium |
| **Preconditions** | Image with EXIF DateTimeOriginal available |
| **Test Input** | Image with EXIF DateTimeOriginal = "2024:06:15 14:30:00" |
| **Test Steps** | 1. Load image with EXIF DateTimeOriginal<br>2. Process image through full pipeline<br>3. Verify date "2024-06-15" is rendered in bottom-right corner<br>4. Verify date is white text on black rectangle<br>5. Load image without EXIF date<br>6. Process image<br>7. Verify no date overlay is present<br>8. Process the same EXIF input with the switch off and compare against the run with it on — the difference is the stamp<br>9. POST the settings form with the switch disabled/enabled — the value lands in the runtime YAML and hot-reloads the pipeline<br>10. POST a partial form without the field — the stored value must survive<br>11. Render the settings page with the stored state disabled — the page must show disabled |
| **Expected Result** | Date is rendered as "YYYY-MM-DD" in bottom-right corner; white text on black rectangle; no overlay when EXIF date is absent; the global switch controls the overlay for every source and defaults to enabled |
| **Verification Method** | Test (Automated) |
| **Actual Result** | 6 automated cases in `tests/test_functional.py::TestFR010DateOverlay`, 2026-11-17 — all pass (offline tier 199 passed / 8 skipped). The production image confirmed it on a real Immich photo: with the switch on the pipeline logs the overlay and draws the rectangle, with it off nothing is drawn. |
| **Status** | Executed — Passed (6 automated cases, 2026-11-17) |

#### TC-FR-011: Preview Generation

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-011 |
| **Requirement** | FR-011 |
| **Title** | Verify three preview versions are saved |
| **Priority** | High |
| **Preconditions** | Image processed through pipeline |
| **Test Input** | Processed image |
| **Test Steps** | 1. Process an image through full pipeline<br>2. Verify `latest_original.jpg` exists in photo directory<br>3. Verify `latest_processed.jpg` exists<br>4. Verify `latest.bmp` exists<br>5. Verify `latest_original.jpg` is 800x480 unprocessed<br>6. Verify `latest_processed.jpg` is dithered<br>7. Verify `latest.bmp` is valid BMP format |
| **Expected Result** | All three preview files are created; `latest_original.jpg` is resized source; `latest_processed.jpg` is fully processed; `latest.bmp` is valid BMP for ESP32 |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-012: Hex Format Conversion

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-012 |
| **Requirement** | FR-012 |
| **Title** | Verify hex format conversion for ESP32 |
| **Priority** | High |
| **Preconditions** | Valid BMP image (800x480) available |
| **Test Input** | BMP image |
| **Test Steps** | 1. Load processed BMP image<br>2. Call `convert_to_hex_format`<br>3. Verify output is BytesIO object<br>4. Verify content is comma-separated hex string<br>5. Verify each byte contains two 4-bit palette indices<br>6. Verify Content-Type is `text/plain`<br>7. Verify filename is `frame.txt` |
| **Expected Result** | Output is comma-separated hex string; high nibble = left pixel, low nibble = right pixel; Content-Type is `text/plain`; filename is `frame.txt` |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-013: Image Delivery to ESP32

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-013-PRE |
| **Requirement** | FR-013 |
| **Title** | Verify image delivery with pre-prepared image |
| **Priority** | High |
| **Preconditions** | Pre-prepared image with status `new` exists |
| **Test Input** | GET request to `/download` |
| **Test Steps** | 1. Prepare image via `/prepare-photo` endpoint<br>2. Verify status file shows `new`<br>3. Send GET request to `/download`<br>4. Verify response is `frame.txt` with hex-encoded image<br>5. Verify status file is updated to `delivered` |
| **Expected Result** | Pre-prepared image is served; status changes from `new` to `delivered`; response is valid hex-encoded image |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-013-OTF |
| **Requirement** | FR-013 |
| **Title** | Verify on-the-fly image delivery |
| **Priority** | High |
| **Preconditions** | No pre-prepared image exists |
| **Test Input** | GET request to `/download` with `batteryCap` header |
| **Test Steps** | 1. Remove any existing status file<br>2. Send GET request to `/download` with `batteryCap: 3300` header<br>3. Verify SUT fetches and processes image from Immich<br>4. Verify response is `frame.txt` with hex-encoded image<br>5. Verify battery voltage is recorded |
| **Expected Result** | Image is fetched and processed on-the-fly; hex-encoded image is served; battery voltage from header is recorded |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-014: Manual Photo Preparation

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-014 |
| **Requirement** | FR-014 |
| **Title** | Verify manual photo preparation via /prepare-photo |
| **Priority** | Medium |
| **Preconditions** | SUT running; Immich accessible |
| **Test Input** | POST request to `/prepare-photo` |
| **Test Steps** | 1. Send POST request to `/prepare-photo`<br>2. Verify SUT fetches image from Immich<br>3. Verify image is processed through pipeline<br>4. Verify all three preview versions are saved<br>5. Verify status file is marked as `new`<br>6. Verify JSON response contains success status and asset_id |
| **Expected Result** | Image is fetched, processed, and saved; status file is `new`; JSON response contains `{"success": true, "asset_id": "..."}` |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-015: Preview Serving

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-015 |
| **Requirement** | FR-015 |
| **Title** | Verify preview image endpoints |
| **Priority** | Medium |
| **Preconditions** | Preview images exist (from prior processing) |
| **Test Input** | GET requests to `/preview-photo`, `/preview-original`, `/preview-processed`, `/preview-delivered` |
| **Test Steps** | 1. Send GET to `/preview-photo`<br>2. Verify JPEG image is returned<br>3. Send GET to `/preview-original`<br>4. Verify unprocessed JPEG is returned<br>5. Send GET to `/preview-processed`<br>6. Verify dithered JPEG is returned<br>7. Send GET to `/preview-delivered`<br>8. Verify last delivered JPEG is returned<br>9. Delete preview files<br>10. Repeat requests<br>11. Verify 404 JSON error is returned for each |
| **Expected Result** | Each endpoint returns correct JPEG image; missing files return 404 with JSON error |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-016: Preview Status

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-016 |
| **Requirement** | FR-016 |
| **Title** | Verify preview status endpoint |
| **Priority** | Medium |
| **Preconditions** | SUT running; status file may or may not exist |
| **Test Input** | GET request to `/preview-status` |
| **Test Steps** | 1. Prepare image via `/prepare-photo`<br>2. Send GET to `/preview-status`<br>3. Verify JSON contains `exists: true`<br>4. Verify `status` is `new`<br>5. Verify `timestamp` is Unix epoch<br>6. Verify `formatted_time` is human-readable<br>7. Download image via `/download`<br>8. Send GET to `/preview-status`<br>9. Verify `status` is `delivered` |
| **Expected Result** | JSON response contains `exists`, `status`, `timestamp`, `formatted_time`; status transitions from `new` to `delivered` after download |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-017: Health Check

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-017-OK |
| **Requirement** | FR-017 |
| **Title** | Verify health check when Immich is reachable |
| **Priority** | High |
| **Preconditions** | SUT running; Immich server accessible |
| **Test Input** | GET request to `/health` |
| **Test Steps** | 1. Send GET to `/health`<br>2. Verify HTTP status is 200<br>3. Verify response is `{"status": "healthy", "immich": "connected"}`<br>4. Send HEAD to `/health`<br>5. Verify HTTP status is 200 |
| **Expected Result** | GET returns 200 with healthy status; HEAD returns 200 |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-017-FAIL |
| **Requirement** | FR-017 |
| **Title** | Verify health check when Immich is unreachable |
| **Priority** | High |
| **Preconditions** | SUT running; Immich server stopped or unreachable |
| **Test Input** | GET request to `/health` |
| **Test Steps** | 1. Stop Immich server or block network access<br>2. Send GET to `/health`<br>3. Verify HTTP status is 503<br>4. Verify response is `{"status": "degraded", "immich": "unreachable"}` |
| **Expected Result** | GET returns 503 with degraded status when Immich ping fails |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-018: Battery Status Reporting

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-018 |
| **Requirement** | FR-018 |
| **Title** | Verify battery status endpoint |
| **Priority** | Medium |
| **Preconditions** | SUT running; no prior battery data |
| **Test Input** | GET request to `/api/battery-status` |
| **Test Steps** | 1. Send GET to `/api/battery-status` before any download<br>2. Verify voltage is 0<br>3. Verify `formatted_timestamp` is null<br>4. Send GET to `/download` with `batteryCap: 3300` header<br>5. Send GET to `/api/battery-status`<br>6. Verify voltage is 3300<br>7. Verify `voltage_v` is 3.3<br>8. Verify percentage is calculated<br>9. Verify `formatted_timestamp` is YYYY-MM-DD HH:MM:SS<br>10. Wait 60 seconds<br>11. Send GET to `/api/battery-status`<br>12. Verify last value is retained (not expired) |
| **Expected Result** | Initial state: voltage=0, formatted_timestamp=null; After download: all fields populated; Value persists indefinitely |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-019: Sleep Duration Calculation

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-019 |
| **Requirement** | FR-019 |
| **Title** | Verify sleep duration calculation |
| **Priority** | High |
| **Preconditions** | SUT running; sleep time range and wakeup interval configured |
| **Test Input** | GET request to `/sleep` |
| **Test Steps** | 1. Configure `wakeup_interval=60`, `sleep_start=22:00`, `sleep_end=06:00`<br>2. Send GET to `/sleep` during active hours<br>3. Verify `sleep_duration` is 60 minutes in ms<br>4. Verify `next_wakeup` is current time + 60 minutes<br>5. Send GET to `/sleep` during sleep range<br>6. Verify wakeup is deferred to sleep_end time<br>7. Configure `wakeup_interval=5` (less than 10 min threshold)<br>8. Send GET to `/sleep`<br>9. Verify next interval is skipped |
| **Expected Result** | Sleep duration respects wakeup_interval; Sleep range defers wakeup; Remaining sleep < 10 min skips interval |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-020: Configuration Management

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-020-START |
| **Requirement** | FR-020 |
| **Title** | Verify configuration loading at startup |
| **Priority** | High |
| **Preconditions** | SUT not running; environment variables set |
| **Test Input** | Environment variables via bashio |
| **Test Steps** | 1. Set environment variables (IMMICH_API_KEY, IMMICH_URL, etc.)<br>2. Start SUT<br>3. Verify configuration is loaded from environment<br>4. Verify all config parameters are accessible in application |
| **Expected Result** | Configuration is loaded from environment variables at startup; all parameters are accessible |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-020-HOT |
| **Requirement** | FR-020 |
| **Title** | Verify configuration hot-reload via YAML file |
| **Priority** | High |
| **Preconditions** | SUT running; watchdog monitoring active |
| **Test Input** | Modified config/config.yaml |
| **Test Steps** | 1. Record current configuration values<br>2. Modify `config/config.yaml` (change album_name)<br>3. Wait up to 2 seconds<br>4. Verify configuration is updated without restart<br>5. Verify new album_name is active |
| **Expected Result** | YAML file changes trigger hot-reload; configuration updates within 2 seconds; no application restart required |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-021: Web Settings Interface

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-021 |
| **Requirement** | FR-021 |
| **Title** | Verify web-based settings UI |
| **Priority** | High |
| **Preconditions** | SUT running; browser or HTTP client available |
| **Test Input** | GET/POST request to `/` |
| **Test Steps** | 1. Send GET to `/`<br>2. Verify HTML settings page is returned<br>3. Verify 3-column photo preview grid exists (delivered, original, processed)<br>4. Verify server connection fields (URL, album)<br>5. Verify display settings (rotation, display mode, image order, dithering method)<br>6. Verify enhancement sliders (color, contrast, dithering strength)<br>7. Verify power management controls (sleep time range, wakeup interval)<br>8. Verify battery status display<br>9. Verify dark/light theme toggle<br>10. Verify prepare new photo button<br>11. Submit form with modified values<br>12. Verify configuration is saved to YAML<br>13. Verify hot-reload is triggered<br>14. Verify the form field names match the add-on option names (`immich_url`, `album_name`, `rotation_angle`, `color_enhance`, `dithering_strength`, `comfyui_entity_id`) (2.3.2)<br>15. Verify a POST with the canonical names and a POST with the legacy short names both land in the same runtime-YAML keys (2.3.2)<br>16. Verify the env-only secrets and the log level are echoed as read-only status and never as inputs (2.3.2)<br>17. Verify each card is labelled with its configuration channel (2.3.2)<br>18. Verify no field name appears twice in the rendered form — both cards of a single form are submitted, and the second value of a duplicated name is dropped (2.4.1)<br>19. Verify the shared ComfyUI settings render exactly once and that the source cards point to them (2.4.1)<br>20. Verify a save from the direct source carries prompt, negative prompt, dimensions, seed and daily maximum through to the runtime YAML (2.4.1) |
| **Expected Result** | All UI elements are present and functional; form submission saves config and triggers hot-reload; page is responsive; the channel a value comes from is visible on the page (2.3.2); every field name in the form is unique and every shared setting is rendered once (2.4.1) |
| **Verification Method** | Test (Manual/Automated) |
| **Actual Result** | 10 automated cases in `tests/test_functional.py` (`TestFR021WebSettings`, `TestFR021SettingsVocabulary`) — all green, 2026-11-15 |
| **Status** | Executed — Passed |

#### TC-FR-022: Image Tracking

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-022 |
| **Requirement** | FR-022 |
| **Title** | Verify image tracking file management |
| **Priority** | Medium |
| **Preconditions** | Album with 3 images; empty tracking.txt |
| **Test Input** | Sequential image downloads |
| **Test Steps** | 1. Download first image<br>2. Verify tracking.txt contains album name on line 1<br>3. Verify asset ID is on line 2<br>4. Download second and third images<br>5. Verify all 3 asset IDs are recorded<br>6. Download fourth image (all shown)<br>7. Verify tracking file is reset (only album name header remains)<br>8. Verify tracking file permissions are 0o666 |
| **Expected Result** | Tracking file records album name and shown asset IDs; file resets after all images shown; permissions are 0o666 |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-023: NTP Time Synchronization

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-023 |
| **Requirement** | FR-023 |
| **Title** | Verify daily NTP synchronization |
| **Priority** | Low |
| **Preconditions** | SUT running; network access to pool.ntp.org |
| **Test Input** | Time-based trigger (04:00) or manual trigger |
| **Test Steps** | 1. Verify NTP sync thread is running<br>2. Check log for NTP sync attempt at 04:00<br>3. Verify system clock is synchronized<br>4. Simulate NTP failure (block pool.ntp.org)<br>5. Verify retry occurs after 3600 seconds<br>6. Verify error is logged |
| **Expected Result** | NTP sync runs daily at 04:00; failed attempts retry after 3600 seconds; errors are logged |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-024: Preview Cleanup

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-024 |
| **Requirement** | FR-024 |
| **Title** | Verify preview file cleanup functionality |
| **Priority** | Medium |
| **Preconditions** | SUT running; multiple preview files exist in photo directory |
| **Test Input** | POST request to /cleanup-previews |
| **Test Steps** | 1. Create multiple preview files with varying ages<br>2. Verify files exist before cleanup<br>3. Send POST to /cleanup-previews<br>4. Verify response contains files_removed count<br>5. Verify old files (>7 days) are removed<br>6. Verify count-based eviction works when >50 files exist<br>7. Verify cleanup does not remove current preview files (latest_original.jpg, latest_processed.jpg, latest.bmp) |
| **Expected Result** | Old/excess preview files are removed; response contains accurate count; current previews are preserved |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-NFR-009: Type Annotations

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-009 |
| **Requirement** | NFR-009 |
| **Title** | Verify type annotations throughout codebase |
| **Priority** | Medium |
| **Preconditions** | app.py source code available |
| **Test Input** | Static analysis of app.py |
| **Test Steps** | 1. Verify `from __future__ import annotations` is present<br>2. Verify all function signatures have parameter and return type hints<br>3. Verify global variables have type annotations<br>4. Verify class attributes have type annotations<br>5. Verify typing module imports (Optional, Dict, Any, Set, Tuple, Callable, List) |
| **Expected Result** | All public functions, class methods, and module-level variables have type annotations |
| **Verification Method** | Inspection |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-025: Health Check Indicator

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-025 |
| **Requirement** | FR-025 |
| **Title** | Verify health check indicator in settings UI |
| **Priority** | Medium |
| **Preconditions** | SUT running; Flask test client available |
| **Test Input** | GET / (settings page) |
| **Test Steps** | 1. Load settings page<br>2. Verify health-status element exists<br>3. Verify health-dot element exists<br>4. Verify healthText element exists<br>5. GET /health returns 200 with status "healthy"<br>6. Simulate Immich unreachable<br>7. GET /health returns 503 with status "degraded" |
| **Expected Result** | Health indicator elements present in HTML; health endpoint returns correct status codes |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-026: UI Settings Improvements

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-026 |
| **Requirement** | FR-026 |
| **Title** | Verify enhanced settings UI features |
| **Priority** | Medium |
| **Preconditions** | SUT running; Flask test client available |
| **Test Input** | GET / (settings page) |
| **Test Steps** | 1. Verify Content-Security-Policy meta tag present<br>2. Verify Referrer-Policy meta tag present<br>3. Verify cleanup button exists<br>4. Verify dynamic copyright year (getFullYear in JS)<br>5. Verify Unicode HTML entities used instead of emoji<br>6. Verify slider output elements have id attributes<br>7. Verify POLL_INTERVALS constants defined<br>8. Verify safeGet helper function defined<br>9. Verify the in-page image zoom (2.5.0): the shared overlay is served, the three Dashboard previews and the gallery renderer are wired to it, and no control opens a new browser window |
| **Expected Result** | All UI improvements present and functional; for step 9 the overlay markup is served, both groups are wired, and no `target="_blank"` remains |
| **Verification Method** | Test (Automated) |
| **Automated Test IDs** | `tests/test_functional.py::TestFR026UISettingsImprovements` — 9 cases (CSP, referrer, cleanup, year, unicode, slider ids, polling constants, `safeGet`, in-page zoom) |
| **Actual Result** | See EPF-RPT-001 §6.10 (run 2026-11-22) |
| **Status** | Executed — Passed (9 cases, 2026-11-22) |

#### TC-FR-025: Health Check Indicator

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-025 |
| **Requirement** | FR-025 |
| **Title** | Verify health check indicator in settings UI |
| **Priority** | Medium |
| **Preconditions** | SUT running; Flask test client available |
| **Test Input** | GET / (settings page) |
| **Test Steps** | 1. Load settings page<br>2. Verify health-status element exists<br>3. Verify health-dot element exists<br>4. Verify healthText element exists<br>5. GET /health returns 200 with status "healthy"<br>6. Simulate Immich unreachable<br>7. GET /health returns 503 with status "degraded" |
| **Expected Result** | Health indicator elements present in HTML; health endpoint returns correct status codes |
| **Verification Method** | Test (Automated) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-FR-026: UI Settings Improvements

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-026 |
| **Requirement** | FR-026 |
| **Title** | Verify enhanced settings UI features |
| **Priority** | Medium |
| **Preconditions** | SUT running; Flask test client available |
| **Test Input** | GET / (settings page) |
| **Test Steps** | 1. Verify Content-Security-Policy meta tag present<br>2. Verify Referrer-Policy meta tag present<br>3. Verify cleanup button exists<br>4. Verify dynamic copyright year (getFullYear in JS)<br>5. Verify Unicode HTML entities used instead of emoji<br>6. Verify slider output elements have id attributes<br>7. Verify POLL_INTERVALS constants defined<br>8. Verify safeGet helper function defined<br>9. Verify the in-page image zoom (2.5.0): the shared overlay is served, the three Dashboard previews and the gallery renderer are wired to it, and no control opens a new browser window |
| **Expected Result** | All UI improvements present and functional; for step 9 the overlay markup is served, both groups are wired, and no `target="_blank"` remains |
| **Verification Method** | Test (Automated) |
| **Automated Test IDs** | `tests/test_functional.py::TestFR026UISettingsImprovements` — 9 cases (CSP, referrer, cleanup, year, unicode, slider ids, polling constants, `safeGet`, in-page zoom) |
| **Actual Result** | See EPF-RPT-001 §6.10 (run 2026-11-22) |
| **Status** | Executed — Passed (9 cases, 2026-11-22) |

---

#### TC-FR-027: Image Source Selection

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-027 |
| **Requirement** | FR-027 |
| **Title** | Verify the configurable image source selects the provider everywhere |
| **Priority** | High |
| **Preconditions** | `image_source` selectable (`immich` / `comfyui_ha` / `comfyui_direct`); `providers.py` factory reachable |
| **Test Input** | `create_provider()` per source; `/health` and the settings page with each source |
| **Test Steps** | 1. Factory returns the Immich / HA / Direct provider for the matching option<br>2. Unknown source raises<br>3. `/health` reports the active source<br>4. The settings page renders the source selector |
| **Expected Result** | The option decides the provider — no route carries source-specific HTTP logic |
| **Verification Method** | Test (Automated) |
| **Automated Test IDs** | `test_providers.py::TestProviderFactory` (4), `::TestMultiSourceIntegration::test_settings_shows_image_source` |
| **Actual Result** | Passed — 5 cases, offline tier |
| **Status** | Executed — Passed (5 cases, 2026-11-20) |

#### TC-FR-028: ComfyUI via Home Assistant Integration

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-028 |
| **Requirement** | FR-028 |
| **Title** | Verify generation through the HA `ai_task` service contract |
| **Priority** | High |
| **Preconditions** | Mocked HA in the offline tier; real HA + `ai_task` entity for the live leg |
| **Test Input** | Service call with `task_name` / `instructions` / `entity_id`; mocked `service_response.url` download |
| **Test Steps** | 1. Health check against HA<br>2. Service call built with the required parameters<br>3. Prompt variables resolved into `instructions`<br>4. Image downloaded through the standard pipeline<br>5. Daily limit enforced (rate limiting)<br>6. HA service error surfaced<br>7. `entity_id` from config wins over env<br>8. Live leg against a real HA (L1) |
| **Expected Result** | The real service contract holds; failures are reported, not swallowed |
| **Verification Method** | Test (Automated) |
| **Automated Test IDs** | `test_providers.py::TestComfyUIHAProvider` (10), `test_live.py::TestLiveComfyUIHA` (L1) |
| **Actual Result** | Passed — 10 offline cases; live leg last run green against a real server (2026-11-17) |
| **Status** | Executed — Passed (10 cases + 1 live, 2026-11-20 / 2026-11-17) |

#### TC-FR-029: ComfyUI Direct (Expert Mode)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-029 |
| **Requirement** | FR-029 |
| **Title** | Verify the direct ComfyUI API path (submit → poll → view) |
| **Priority** | Medium |
| **Preconditions** | Mocked ComfyUI server in the offline tier; real server for the live leg (TC-L10) |
| **Test Input** | Built-in graph, pasted API-format graph, checkpoint auto-detection, custom workflow |
| **Test Steps** | 1. Health check<br>2. Default graph built when nothing is configured<br>3. Random seed applied<br>4. Explicit checkpoint honoured; otherwise detected from `/object_info`<br>5. Fallback to the built-in checkpoint<br>6. Custom workflow skips the checkpoint lookup<br>7. Named-workflow selection (shared with **TC-FR-033**) |
| **Expected Result** | Queue + poll + view all work; a pasted graph is submitted unchanged |
| **Verification Method** | Test (Automated) |
| **Automated Test IDs** | `test_providers.py::TestComfyUIDirectProvider` (9), `::TestComfyUIWorkflowSelection` (10, shared), `test_live.py::TestLiveComfyUIDirect` (L1) |
| **Actual Result** | Passed — 9 offline cases (+10 shared with TC-FR-033); live leg green 2026-11-17 |
| **Status** | Executed — Passed (9 cases + shared + 1 live, 2026-11-20 / 2026-11-17) |

#### TC-FR-030: Prompt Template Variables

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-030 |
| **Requirement** | FR-030 |
| **Title** | Verify prompt variable resolution at generation time |
| **Priority** | Medium |
| **Preconditions** | `resolve_prompt_variables` importable; deterministic where asserted |
| **Test Input** | `{time_of_day}`, `{weather}`, `{season}`, `{day_of_week}`, `{month}`, `{random_element}`, unknown placeholder |
| **Test Steps** | 1. Each supported variable resolves<br>2. Multiple variables in one prompt<br>3. No variables → unchanged<br>4. Unknown placeholders pass through untouched |
| **Expected Result** | Context values substituted; unknown placeholders survive verbatim |
| **Verification Method** | Test (Automated) |
| **Automated Test IDs** | `test_providers.py::TestPromptVariables` (6) |
| **Actual Result** | Passed — 6 cases, offline tier |
| **Status** | Executed — Passed (6 cases, 2026-11-20) |

#### TC-FR-031: Generation Status API

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-031 |
| **Requirement** | FR-031 |
| **Title** | Verify `/api/generation-status` and the persistence tracker |
| **Priority** | Medium |
| **Preconditions** | Tracker file on a temporary path; NTP/watchdog threads mocked |
| **Test Input** | `GET /api/generation-status` for ComfyUI and for Immich; tracker file reload |
| **Test Steps** | 1. Count starts at zero<br>2. Logged generation appears<br>3. Multiple generations accumulate<br>4. `last_generation` timestamp recorded<br>5. History survives a reload (persistence)<br>6. Daily counter resets on the next day<br>7. Non-ComfyUI source returns zeros |
| **Expected Result** | `source` / `count_today` / `max_per_day` / `last_generation` accurate; persisted in JSON |
| **Verification Method** | Test (Automated) |
| **Automated Test IDs** | `test_providers.py::TestGenerationTracker` (6), `::TestMultiSourceIntegration::test_generation_status_immich`; live `test_live.py::TestLiveGenerationStatus` (L1) |
| **Actual Result** | Passed — 7 offline cases; live leg green 2026-11-17 |
| **Status** | Executed — Passed (7 cases + 1 live, 2026-11-20 / 2026-11-17) |

#### TC-FR-032: Preview Gallery History

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-032 |
| **Requirement** | FR-032 |
| **Title** | Verify the archived preview gallery (correlation, grouping, limits, live-slot safety) |
| **Priority** | Medium |
| **Preconditions** | SUT running with the Immich source mocked; filesystem isolated to `tmp_path`; placeholder preview files (never decoded by these cases) |
| **Test Input** | 24 automated cases in `tests/test_gallery_history.py` (offline tier L0) |
| **Test Steps** | 1. Verify shot-id sanitisation (filename-safe charset, separator stripping, 64-char cap, ts+uuid fallback)<br>2. Verify the archive hook copies the live pair into `photos/gallery/` under the shot id<br>3. Verify the reader groups by shot id, sorts newest first and reports the shot count<br>4. Verify entry URLs are relative `./preview-file/...` (ingress-safe)<br>5. Verify pruning caps whole **shots** by count and by age — the newest N shots survive, each of them complete<br>6. Verify pruning never splits a shot: with the per-pattern orderings crossed (so per-pattern pruning would have split the boundary shots), every survivor still holds both of its files<br>7. Verify the pruner and the reader report the same set — the cap means shots on both sides<br>8. Verify a gallery-directory file without a shot id is neither deleted nor counted against the cap<br>9. Verify the live single slot (`latest.*`) is never pruned<br>10. Verify POST /prepare-photo fires the archive and leaves the hand-shake status at `new`<br>11. Verify the option round-trip: settings form -> runtime YAML -> effective limits (defaults 50 / 7 days)<br>12. Verify a form submitted without gallery fields keeps the defaults |
| **Expected Result** | One archived pair per shot; grouped reader output; **per-shot** pruning within both limits (a shot is dropped whole, never half a pair); pruner and reader agree on what the limits count; live slot untouched; configured options take effect without a restart |
| **Verification Method** | Test (Automated) |
| **Actual Result** | 24/24 passed (offline tier L0, 2026-11-20) |
| **Status** | Executed — Passed |

---

#### TC-FR-033: Named ComfyUI Workflow Selection

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-033 |
| **Requirement** | FR-033 |
| **Title** | Verify the named-workflow list, the selection dropdown and the per-entry overrides |
| **Priority** | Medium |
| **Preconditions** | Provider cases with ComfyUI mocked through `responses`; settings-page cases on the Flask test client; live cases opt-in (real ComfyUI server via the git-ignored `.env`) |
| **Test Input** | 11 cases in `tests/test_providers.py` (`TestComfyUIWorkflowSelection`) + 7 cases in `tests/test_functional.py` (`TestFR033WorkflowSelection`) — offline tier L0; 3 cases in `tests/test_live.py` |
| **Test Steps** | 1. Verify that with no list and no selection the graph, prompt and negative prompt are exactly the pre-2.4.0 built-in ones<br>2. Verify the active entry is picked from the list by name, and that an unknown name falls back with a warning<br>3. Verify explicit node mapping writes the run's prompt into a non-`CLIPTextEncode` input and the seed into the mapped node<br>4. Verify the generic scan still fills plain `text` nodes and that an entry prompt override wins over the global prompt<br>5. Verify entry sampling values are applied to the graph, and that a pasted graph keeps its own values when the entry sets none<br>6. Verify an unparsable entry JSON falls back to the built-in graph<br>7. Verify a graph that carries its own model node never triggers the checkpoint lookup<br>8. Verify the factory passes list and selection through to the provider<br>9. Verify the form renders the dropdown and the slots, and that a save round-trips name, API JSON and node mapping into the runtime YAML<br>10. Verify save-time validation rejects duplicate names, UI-format graphs, oversized JSON and a selection without a slot (HTTP 400, message names the export button)<br>11. Verify a POST without workflow fields keeps the stored list<br>12. *(live tier)* built-in graph, selection round trip and a real exported graph each produce a real generation on the reference server |
| **Expected Result** | The selection drives generation without a restart; entry values win over globals; invalid configurations are refused at save time with an actionable message; with no list the behaviour is byte-for-byte the pre-2.4.0 behaviour |
| **Verification Method** | Test (Automated) |
| **Actual Result** | 18/18 offline passed (2026-11-15); 3/3 live passed against the reference ComfyUI (2026-11-15) — see EPF-RPT-001 §6.1/§6.4 |
| **Status** | Executed — Passed |

---

#### TC-FR-034: Frame Orientation (Landscape / Portrait)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-034 |
| **Requirement** | FR-034 |
| **Title** | Verify the orientation setting, the orientation-aware auto-rotation, the 800×480 buffer contract and the settings-page round trip |
| **Priority** | Medium |
| **Preconditions** | SUT running with the Immich source mocked; filesystem isolated to `tmp_path`; marker images (white with one red corner pixel) make the rotation direction observable through the real Cython pipeline |
| **Test Input** | 14 automated cases in `tests/test_functional.py` (`TestFR034FrameOrientation`) — offline tier L0 |
| **Test Steps** | 1. Verify the default is `landscape` and the page carries the orientation attribute and the select<br>2. Verify the page shows the stored value (portrait) and the matching `<option ... selected>`<br>3. Verify the form round-trips `portrait` → runtime YAML → effective config (and back to `landscape`)<br>4. Verify a POST without the field keeps the stored orientation<br>5. Verify a value other than landscape/portrait is refused with HTTP 400 and nothing is stored<br>6. Verify a portrait source on a portrait frame is **not** auto-rotated (marker stays put; output 480×800)<br>7. Verify a landscape source on a portrait frame **is** auto-rotated 90° CCW (marker top-left → bottom-left; output 480×800)<br>8. Verify a portrait source on a landscape frame is auto-rotated (output 800×480)<br>9. Verify a square source is never auto-rotated<br>10. Verify `rotation_angle` adds to the auto-rotation (auto 90° + user 180° = 270°)<br>11. **Buffer guard:** portrait mode still hands the frame an 800×480 `latest.bmp` (content pre-rotated 90° CCW, marker at the expected corner) while the web preview stays 480×800<br>12. **Buffer guard:** in landscape mode the BMP is the web image itself (no extra rotation) |
| **Expected Result** | `frame_orientation` is a top-level runtime key like `date_overlay`; invalid values are refused like `rotation`; the auto-rotation fires only on a real orientation mismatch; the frame buffer is 800×480 in both modes (the hardware contract) |
| **Verification Method** | Test (Automated) |
| **Actual Result** | 14/14 passed (offline tier L0, 2026-11-28; 2.6.6/2.6.8 re-proven against a real Immich with the real `app.py`: `latest.bmp` 800×480, `latest_processed.jpg` 480×800, content upright) |
| **Status** | Executed — Passed |

#### TC-FR-035: Frame Flipped (180° Mounting Compensation)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-035 |
| **Requirement** | FR-035 |
| **Title** | Verify the 180° mounting compensation acts on the frame buffer only, so dashboard and physical frame match |
| **Priority** | Medium |
| **Preconditions** | SUT running with the Immich source mocked; filesystem isolated to `tmp_path`; marker images as in TC-FR-034 |
| **Test Input** | 6 automated cases in `tests/test_functional.py` (`TestFR035FrameFlipped`) — offline tier L0 |
| **Test Steps** | 1. Verify the default is `false` and the page carries the `frame_flipped` select<br>2. Verify the settings round trip: POST `enabled` → runtime YAML + effective config `true`; POST `disabled` → `false`<br>3. Verify a POST without the field keeps the stored value (the 2.4.3b silence rule)<br>4. Verify the **shared pipeline ignores the flip**: with the flip on, `scale_img_in_memory` leaves the marker top-left (no rotation applied there)<br>5. **Landscape + flip:** `latest_processed.jpg` keeps the marker top-left (dashboard unchanged) while `latest.bmp` moves it to bottom-right (the 180° pre-rotation on the buffer alone)<br>6. **Portrait + flip:** the flip stacks on the 90° pre-rotation for the buffer (marker web (0,0) → buffer (799,0)) while the web preview keeps the viewer-oriented image |
| **Expected Result** | `frame_flipped` is a top-level runtime key seeded from the add-on option; enabling it rotates the frame buffer 180° **without touching the web preview**, so a 180°-mounted panel shows an upright picture that matches the dashboard |
| **Verification Method** | Test (Automated) |
| **Actual Result** | 6/6 passed (offline tier L0, 2026-11-28); real Immich e2e on the 2.6.10 code: the BMP is the 180° version of the unchanged web image (pixel-difference 0.8M vs 19.8M against the unrotated) |
| **Status** | Executed — Passed |

---

#### TC-FR-036: Header Pills Only – Redundant Dashboard View Cards Removed (FR-036)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-036 |
| **Requirement** | FR-036 |
| **Title** | The dashboard view contains no redundant Health / Battery / Photo status cards; only the ComfyUI generation card remains; the removed View-card IDs do not reappear in the HTML |
| **Priority** | Medium |
| **Preconditions** | SUT running with the Immich source mocked; filesystem isolated to `tmp_path` |
| **Test Input** | The HTML of the settings page (fetched via the Flask test client); the response bodies of `GET /health`, `GET /api/battery-status`, `GET /preview-status` |
| **Test Steps** | **Offline (structural):** 1. Fetch the settings page HTML.<br>2. Assert the six removed View-card IDs (`healthText2`, `healthTime2`, `batteryPercentage`, `batteryVoltage`, `photoStatus`, `photoStatusTime`) do NOT appear as `id="…"` attributes in the HTML.<br>3. Assert the `generationInfo` card is present with `class="status-card hidden"`. |
| **Docker integration** | `tests/test_docker_integration.py::TestDockerStatusCards` – starts the real container, polls the live endpoints, and asserts the served HTML does NOT contain any of the six removed IDs |

#### TC-FR-037: Configuration Channel Separation – Manifest Carries Connection Options Only (FR-037)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-037 |
| **Requirement** | FR-037 |
| **Title** | The manifest defines only connection/secret/source options (19 fields); the 17 display/behaviour settings are owned by the settings page; the env/seed path is unaffected by the schema trim |
| **Priority** | High |
| **Preconditions** | SUT imported with an isolated filesystem (`tmp_path`) and the standard test env; the repository manifest `epf-eink-addon/config.yaml` readable |
| **Test Input** | The manifest YAML; the test environment with legacy seed values set (`ROTATION_ANGLE=90`, `FRAME_ORIENTATION=portrait`, `SLEEP_START_HOUR=22`, `GALLERY_MAX_COUNT=42`) |
| **Test Steps** | **Automated (`tests/test_options_channel.py`):** 1. Load the manifest and assert the **19 kept options** are present in both `options:` and `schema:` with the specified types (`image_source`/`log_level` list, `comfyui_width`/`comfyui_height`/`comfyui_max_generations`/`comfyui_seed` int, the rest str).<br>2. Assert the **17 display options** are absent from both `options:` and `schema:` (regression guard).<br>3. Assert `set(options keys) == set(schema keys)` (manifest invariant).<br>4. With the four legacy env values set (none of them in the schema any more), freshly import the app module and assert `DEFAULT_CONFIG` is seeded from them (`rotation=90`, `frame_orientation=portrait`, `sleep_start_hour=22`, `gallery.max_count=42`) — a field that survives in `options.json` keeps its first-start seeding effect although it is no longer an add-on option. |
| **Expected Result** | The manifest carries exactly the 19 connection/secret/source options (typed, in `options:` and `schema:`); the 17 display settings are absent from both; the key sets are identical; the four legacy env values are still seeded into `DEFAULT_CONFIG` (the schema trim does not change the seed path) |
| **Verification Method** | Test (automated) |
| **Actual Result** | 4/4 passed (2026-11-28): the 19 kept options are present in `options:`/`schema:` with the IFR-004 types; the 17 display options are absent from both; the key sets are identical; `ROTATION_ANGLE=90`, `FRAME_ORIENTATION=portrait`, `SLEEP_START_HOUR=22`, `GALLERY_MAX_COUNT=42` all seed a fresh `DEFAULT_CONFIG` although none of the four is an add-on option any more |
| **Status** | Executed — Passed |

#### TC-FR-038: Panel Colour Calibration — Measured Palette (FR-038)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-038 |
| **Requirement** | FR-038 |
| **Title** | Measured per-panel palette drives both dither algorithms; default-off stays byte-identical; the card is served once via `/download`; the wire colour-codes are unchanged |
| **Priority** | High |
| **Status** | Planned (2.9.0, `tests/test_calibration.py`) |
| **Preconditions** | SUT imported with env + NTP + watchdog mocked; filesystem isolated to `tmp_path`; a synthetic calibration-card image (6 known solid colours + 3 checkerboards) generated in-test |
| **Test Input** | Synthetic card photos (perfect + one outlier); corner marks (all 8 orderings); a `calibration.json` round-trip; the settings page HTML |
| **Test Steps** | 1. **Storage:** `save()` → `current()` round-trips palette/dot_gain/measured_at/photos_used; `reset()` deletes the file; malformed JSON falls back to `defaults()`. <br>2. **`measure()` on a synthetic perfect card:** returns `usable=true`, the six measured colours ≈ the known values, and a `dot_gain` inside `DOT_GAIN_RANGE`. <br>3. **Outlier rejection:** a second photo whose colours are off by ≥ `OUTLIER` is dropped; the combined result uses the median of the usable photos. <br>4. **Corner order:** the same card is recognised for all 8 corner orderings (the solver tries the 8 placements). <br>5. **Card render:** `calibration_card()` is 800×480 with 9 cells (6 solids + 3 checkerboards). <br>6. **`/download` one-shot:** with `calibration_pending` set, `/download` returns the card's hex **once** (early-return before the `latest.bmp` check), then the flag clears and the next poll is normal. <br>7. **Additive guard (7.1):** with `calibration.on=false`, `convert_image(img, strength)` (no palette arg) is **byte-identical** to the 2.8.0 output; with the measured palette the indices differ. <br>8. **Remap guard:** the dither output, repacked via `depalette_image` with the measured palette, stays in the 7-slot space {0,1,2,3,5,6} (slot 4 unused) — the wire colour-coding is unchanged. <br>9. **Both algorithms:** the measured palette is applied identically to Floyd and Atkinson (algorithm-independent). |
| **Expected Result** | The calibration is opt-in and additive (off = today, byte-identical); on, the measured 6-colour palette (fixed order) drives both ditherers; the card is served once via `/download` with no firmware/wire change; photos are never stored; the result is hot-reloaded |
| **Verification Method** | Test (automated) |
| **Actual Result** | _Planned — to be filled when `tests/test_calibration.py` is written (2.9.0)_ |
| **Status** | Not Executed — Planned |

#### TC-FR-039: Calibration Correction Mode — Correction Table + dot_gain (FR-039)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-039 |
| **Requirement** | FR-039 |
| **Title** | The per-pixel pre-correction table is built once (Apply), LRU-cached, deterministic, and differs between Floyd and Atkinson; the hot render adds only a single LUT pass |
| **Priority** | Medium |
| **Status** | Executed — Passed (2.10.0, `tests/test_calibration.py` `TestPhase2`) |
| **Preconditions** | A measured palette + `dot_gain` from TC-FR-038; the Cython module available; the table built for a fixed `(method, strength, palette, dot_gain, chroma, warmth, tint)` key |
| **Test Input** | Two identical build requests (same key) and two different ones (Floyd vs Atkinson; `strength=0` vs `strength=1`); a synthetic image for the hot render |
| **Test Steps** | 1. **Determinism:** building the table twice for the same key yields an identical table (byte-equal). <br>2. **`strength=0`:** the pre-correction is the identity (output ≈ uncorrected, within dither noise) — a clean off-switch. <br>3. **LUT vectorization:** the hot render `corrected = img + strength·(trilinear(table, img) − img)` is a single vectorized pass; a spot-check at a known grid point matches the table value. <br>4. **Algorithm split:** the Floyd table and the Atkinson table differ (matching forward dither per algorithm). <br>5. **LRU bound:** a 5th distinct key evicts the least-recently-used entry (max 4 cached). <br>6. **Fallback:** with no table built (or `strength=0`) the mode falls back to FR-038 (measured palette only). |
| **Expected Result** | The correction table is built once at Apply, cached (≤ 4), deterministic, and algorithm-specific; the hot render adds only one vectorized LUT pass; `strength=0` is a clean off-switch |
| **Verification Method** | Test (automated) |
| **Actual Result** | Executed 2026-11-28 — passed (table shape `(17,17,17,3)`, bounded 0..255; deterministic per key; Floyd vs Atkinson differ; `strength=0` is a no-op; the LRU re-keys on a changed setting; cold build ≈ 2.6 s < 15 s) |
| **Status** | Executed — Passed |

#### TC-FR-040: Geometric Calibration Measurement — Framed / Matted / Perspective Card (FR-040)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-040 |
| **Requirement** | FR-040 |
| **Title** | A card photographed in a frame / behind glass / rotated / in perspective is located by its corners (auto or manual) and measured correctly; unusable photos get a plain-English reason instead of a 400 |
| **Priority** | High |
| **Status** | Executed — Passed (2.11.0; 2.11.1 adds the non-PURE-panel regression + sRGB inverse; 2.11.2 corrects the orientation key to a palette-agnostic brightness-extreme rule and adds `test_rotated_nonpure_panel_orientation`, `tests/test_calibration.py`; 2.11.3 corrects the per-photo usable surfacing, draws the corner markers, and applies corners to all photos by default) |
| **Preconditions** | The 3×3 reference card (built-in PURE reference); a photo with the card inside a matte / frame, optionally rotated or perspective-warped; the Cython module available |
| **Test Input** | (a) the PURE card in-memory, (b) the card rotated 90° inside a beige canvas, (c) a homography corner mapping, (d) a uniform-background framed card (auto-detect), (e) over- / under-exposed cards, (f) the 3 real field photos (mounted at `/shots`, CI-absent) |
| **Test Steps** | 1. **Rotated + framed, explicit corners:** `_read_photo` on a 90°-rotated card in a matte, corners given → palette ≈ the dimmed reference, no `unexpected`. <br>2. **Homography round-trip:** the 8-param homography maps the card's 4 corners onto the marked photo corners (the geometry that makes perspective work). <br>3. **Auto-detect on a uniform background:** `_auto_corners` locates the card's bbox. <br>4. **Median outlier pass:** one wildly-different photo is dropped; the median tracks the good photos. <br>5. **Blocking flags:** a clipped (white = 1.0) photo → `overexposed`; a too-dim photo → `too_dark`; both make the batch unusable. <br>6. **Route round-trip:** POSTing 3 dimmed-card JPEGs returns a usable palette; a non-card photo makes the batch unusable (200 + `usable=false`, **not** a 400). <br>7. **Field acceptance:** the 3 real field photos open and run through `measure` without the old 400 (skips in CI; full *usable* gate = L4 with marked corners). <br>8. **Non-PURE panel (2.11.1/2.11.2 regression):** a card carrying a dimmed, chroma-shifted panel palette (≈50 CIELAB from the PURE reference) is framed on a wall and measured with explicit corners → the batch is *usable* and the palette ≈ the real panel; orientation is fixed by the **brightness-extreme key** (the white cell is the brightest and the black cell the darkest solid region — only the correct placement satisfies both, so rotation + mirror are fixed independent of the colours), and the reported palette round-trips through the correct linear→sRGB inverse (a dark cell reads dark, not a lifted midtone). <br>9. **Rotated non-PURE panel (2.11.2):** a 90°-rotated card of a non-PURE palette, corners given → the palette still matches the reference (the brightness-extreme key orients a non-PURE panel under rotation, which the CIELAB-vs-PURE fit cannot). | 
| **Expected Result** | A framed / matted / rotated / perspective card is measurable from its corners (auto or manual); unusable photos are reported with a problem token (no 400); the palette is the sRGB median of the usable photos |
| **Verification Method** | Test (automated + field) |
| **Actual Result** | Executed 2026-11-30 (2.11.0) and re-run 2026-12-01 (2.11.1) and re-run 2026-12-01 (2.11.2) — passed (rotated+framed card reads to ≈ the reference; homography corners map exactly; auto-detect finds the card on a uniform background; median tracks the good photos; over-/under-exposure block; the route returns a usable palette for dimmed cards and `usable=false` for a non-card; the 3 real field photos open and measure without the 400; the **2.11.1** non-PURE-panel regression passes and the **2.11.2** rotated-non-PURE regression passes — orientation fixed by the palette-agnostic brightness-extreme key, glare a non-blocking warning, dark-channel sRGB inverse corrected; the **2.11.3** UX — per-photo `usable` flag, drawn numbered corner markers, apply-to-all, and glare-as-a-note — is verified in a real browser against the 3 field photos) |
| **Status** | Executed — Passed |

---

#### TC-FR-041: Persistent Data Directory — settings & calibration survive update / reinstall (FR-041)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-041 |
| **Requirement** | FR-041 |
| **Title** | All add-on state lives under one HA-persisted data root and survives a container recreate; a settings backup is downloadable |
| **Priority** | High |
| **Status** | Executed — Passed (2.12.0, 2026-12-02) |
| **Preconditions** | The app imported with `EPF_DATA_DIR` set (no `CONFIG_PATH` / `IMMICH_PHOTO_DEST`); a writable data root |
| **Test Input** | (a) `EPF_DATA_DIR` pointed at a fresh dir, (b) a populated runtime YAML for the backup endpoint |
| **Test Steps** | 1. **Path derivation:** import the app with only `EPF_DATA_DIR` set → `config_path == <root>/config/config.yaml` and `photo_dir == <root>/photos` (both derive from the single data root; none left in the image layer). <br>2. **Backup endpoint:** `GET /settings/backup` returns 200 with a non-empty `.tar.gz` of `config.yaml` + `calibration.json`. |
| **Expected Result** | Every persistent path is derived from the one data root; the one-click settings backup downloads a non-empty tarball |
| **Verification Method** | Test (automated) + field (a saved value survives a container recreate against the same mount) |
| **Actual Result** | Both offline cases pass; in a Docker repro a saved `frame_orientation` survives destroying + recreating the container against the same named volume (the update simulation), while pre-2.12.0 the value was lost with the ephemeral `/app` |
| **Status** | Executed — Passed |

---

#### TC-FR-042: Frame Wire Contract — firmware co-location & parser pinning (FR-042)

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-FR-042 |
| **Requirement** | FR-042 |
| **Title** | The server's `/download` serialization and the firmware's hex-token parser agree, pinned independently from both sides |
| **Priority** | Medium |
| **Status** | Executed — Passed (2.13.0, 2026-12-11) |
| **Preconditions** | L0 test image for the server side; g++ or Docker `gcc:13` for the device side |
| **Test Input** | (a) deterministic test images through `convert_to_hex_format()`, (b) the same streams through the compiled `firmware/test/contract_check` binary |
| **Test Steps** | 1. **Device side** (`firmware/run-tests.sh` → `firmware/test/test_frame_parser.cpp`, 29 checks): delimiter semantics (`, \n \r \0`), chunk-boundary independence, EOF flush, consecutive-delimiter tolerance, lowercase hex, the legacy `};`-hazard (parses as a spurious `0x00`), and a full 800×480 → 192 000-byte round trip against an independent reference packing. <br>2. **Server side** (`tests/test_frame_contract.py`, `TestFR042FrameContract`): output equals an independent NumPy reference (nearest-palette index, `>3 → +1` panel-LUT remap, high nibble = even column); exactly 192 000 uppercase-hex tokens; `,\n` after every 16 tokens; no trailing delimiter; no `};`/`}`/`;` anywhere; odd-width padding; the `/download` route obeys the same contract. <br>3. **Cross-language:** feed the real server output through the compiled parser binary (`EPF_CONTRACT_CHECK=…`) and compare byte-for-byte. |
| **Expected Result** | Both suites green; the cross-language round trip reproduces the reference panel bytes exactly |
| **Verification Method** | Test (automated, both suites) |
| **Actual Result** | Device side 29/29 checks green (Docker `gcc:13`); server side 8/8 green incl. the cross-language round trip with a statically linked parser binary (2026-12-11) |
| **Status** | Executed — Passed |

---

### 3.2 Non-Functional Requirements Test Cases

#### TC-NFR-001: Multi-Architecture Support

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-001 |
| **Requirement** | NFR-001 |
| **Title** | Verify multi-architecture build and runtime |
| **Priority** | High |
| **Preconditions** | Docker build environment; access to multi-arch builders |
| **Test Input** | Build command for each architecture |
| **Test Steps** | 1. Build container for armhf<br>2. Verify build succeeds<br>3. Build for armv7, aarch64, amd64, i386<br>4. Verify each build succeeds<br>5. Verify base image is Debian Bookworm<br>6. Run container on each architecture<br>7. Verify application starts successfully |
| **Expected Result** | Container builds and runs on all 5 architectures; base image is Debian Bookworm |
| **Verification Method** | Inspection, Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-NFR-002: Startup Behavior

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-002 |
| **Requirement** | NFR-002 |
| **Title** | Verify application startup configuration |
| **Priority** | High |
| **Preconditions** | Add-on installed in Home Assistant |
| **Test Input** | config.yaml inspection |
| **Test Steps** | 1. Inspect config.yaml<br>2. Verify `type: application`<br>3. Verify `boot: auto`<br>4. Verify `init: false`<br>5. Verify `ingress: true`<br>6. Verify `ingress_port: 5000`<br>7. Start add-on<br>8. Verify container starts without init system |
| **Expected Result** | All startup configuration values match specification; container starts correctly |
| **Verification Method** | Inspection |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-NFR-003: Container Health Monitoring

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-003 |
| **Requirement** | NFR-003 |
| **Title** | Verify Docker health check configuration |
| **Priority** | High |
| **Preconditions** | Container is running |
| **Test Input** | Docker inspect command |
| **Test Steps** | 1. Run `docker inspect` on running container<br>2. Verify HEALTHCHECK is defined<br>3. Verify interval is 30 seconds<br>4. Verify timeout is 10 seconds<br>5. Verify start_period is 60 seconds<br>6. Verify retries is 3<br>7. Verify health check URL is `http://localhost:5000/health` |
| **Expected Result** | HEALTHCHECK is configured with specified parameters; health endpoint is polled correctly |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-NFR-004: Logging

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-004 |
| **Requirement** | NFR-004 |
| **Title** | Verify structured logging configuration |
| **Priority** | High |
| **Preconditions** | SUT running |
| **Test Input** | Log output inspection |
| **Test Steps** | 1. Start SUT<br>2. Capture stdout output<br>3. Verify log format matches `%(asctime)s - %(name)s - %(levelname)s - %(message)s`<br>4. Verify default log level is INFO<br>5. Change `log_level` to `debug`<br>6. Verify DEBUG messages appear<br>7. Change to `error`<br>8. Verify only ERROR messages appear |
| **Expected Result** | Log format matches specification; log level is configurable; default is INFO |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-NFR-005: Gunicorn Production Server

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-005 |
| **Requirement** | NFR-005 |
| **Title** | Verify Gunicorn server configuration |
| **Priority** | High |
| **Preconditions** | SUT running |
| **Test Input** | run.sh inspection; process inspection |
| **Test Steps** | 1. Inspect run.sh<br>2. Verify gunicorn command includes `--workers 2`<br>3. Verify `--threads 2`<br>4. Verify `--timeout 120`<br>5. Verify bind is `0.0.0.0:5000`<br>6. Verify running processes show 2 gunicorn workers |
| **Expected Result** | Gunicorn is configured with 2 workers, 2 threads, 120s timeout, bound to 0.0.0.0:5000 |
| **Verification Method** | Inspection |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-NFR-006: Response Time

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-006 |
| **Requirement** | NFR-006 |
| **Title** | Verify image processing completes within timeout |
| **Priority** | Medium |
| **Preconditions** | SUT running; test images available |
| **Test Input** | 800x480 test image |
| **Test Steps** | 1. Start timer<br>2. Trigger image processing via `/prepare-photo`<br>3. Stop timer when processing completes<br>4. Verify processing time is under 120 seconds<br>5. Verify Cython module was used (check logs) |
| **Expected Result** | Image processing completes within 120 seconds; Cython module is used for performance-critical operations |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-NFR-007: Memory Footprint

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-007 |
| **Requirement** | NFR-007 |
| **Title** | Verify memory usage during image processing |
| **Priority** | Medium |
| **Preconditions** | SUT running; memory monitoring tool available |
| **Test Input** | 800x480 image processing |
| **Test Steps** | 1. Record baseline memory usage<br>2. Trigger image processing<br>3. Monitor peak memory during processing<br>4. Verify numpy arrays are 800x480x3 (~1.1 MB each)<br>5. Verify memory is released after processing<br>6. Verify total memory is within typical HA host constraints |
| **Expected Result** | Memory usage is within acceptable limits; numpy arrays are correct size; memory is properly released |
| **Verification Method** | Analysis |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-NFR-008: Theme Support

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-008 |
| **Requirement** | NFR-008 |
| **Title** | Verify web UI theme support |
| **Priority** | Low |
| **Preconditions** | SUT running; browser available |
| **Test Input** | Theme toggle interaction |
| **Test Steps** | 1. Open settings page in browser<br>2. Verify default theme (light) is applied<br>3. Click theme toggle<br>4. Verify dark theme is applied<br>5. Verify CSS custom properties change<br>6. Refresh browser<br>7. Verify theme preference is persisted from localStorage |
| **Expected Result** | Both light and dark themes are functional; theme preference persists across page reloads via localStorage |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

---

### 3.3 Interface Requirements Test Cases

#### TC-IFR-001: Immich REST API

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-IFR-001 |
| **Requirement** | IFR-001 |
| **Title** | Verify Immich API integration |
| **Priority** | High |
| **Preconditions** | Immich server running; valid API key |
| **Test Input** | API requests to Immich endpoints |
| **Test Steps** | 1. Verify SUT calls `GET /api/albums` to list albums<br>2. Verify SUT calls `GET /api/albums/{id}` for assets<br>3. Verify SUT calls `GET /api/assets/{id}/original` for download<br>4. Verify SUT calls `GET /api/server/ping` for health<br>5. Verify `x-api-key` header is included in all requests<br>6. Verify request timeouts are 10-30 seconds |
| **Expected Result** | All specified endpoints are called correctly; API key header is present; timeouts are within range |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-IFR-002: ESP32 Client Interface

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-IFR-002 |
| **Requirement** | IFR-002 |
| **Title** | Verify ESP32 HTTP client interface |
| **Priority** | High |
| **Preconditions** | SUT running on port 5000 |
| **Test Input** | HTTP GET request with batteryCap header |
| **Test Steps** | 1. Send GET to `/download` without batteryCap<br>2. Verify response is served<br>3. Send GET with `batteryCap: 3500` header<br>4. Verify response is `text/plain`<br>5. Verify Content-Disposition filename is `frame.txt`<br>6. Verify body is comma-separated hex-encoded pixel data |
| **Expected Result** | ESP32 clients are served correctly; batteryCap header is optional; response format is correct |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-IFR-003: Home Assistant Ingress

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-IFR-003 |
| **Requirement** | IFR-003 |
| **Title** | Verify HA Ingress integration |
| **Priority** | High |
| **Preconditions** | Add-on installed in Home Assistant |
| **Test Input** | Access via HA Ingress URL |
| **Test Steps** | 1. Access add-on via HA UI<br>2. Verify web UI loads under `/api/hassio_ingress/` path<br>3. Verify all resources (CSS, JS, images) load correctly<br>4. Verify form submissions work through proxy<br>5. Verify ProxyFix middleware handles reverse proxy headers |
| **Expected Result** | Web UI functions correctly under HA Ingress; all resources load; ProxyFix handles proxy headers |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-IFR-004: Configuration Schema

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-IFR-004 |
| **Requirement** | IFR-004 |
| **Title** | Verify configuration schema |
| **Priority** | High |
| **Preconditions** | config.yaml available |
| **Test Input** | config.yaml inspection |
| **Test Steps** | 1. Load `epf-eink-addon/config.yaml` as YAML and inspect `options:` / `schema:`<br>2. Verify **all 19** fields of the re-worded IFR-004 are present in both, with the specified types and ranges (`image_source` list, `log_level` list, `comfyui_width/height` int 256-2048, `comfyui_max_generations` int 1-200, `comfyui_seed` int -1..999999999, the remaining str fields)<br>3. Verify the **17 display/behaviour settings** (`rotation_angle`, `color_enhance`, `contrast`, `dithering_strength`, `display_mode`, `image_order`, `dithering_method`, `date_overlay`, `frame_orientation`, `frame_flipped`, `gallery_max_count`, `gallery_retention_days`, `wakeup_interval`, `sleep_start_hour`, `sleep_start_minute`, `sleep_end_hour`, `sleep_end_minute`) are **absent** from both `options:` and `schema:` (FR-037 — regression guard against re-introducing them)<br>4. Verify `set(options keys) == set(schema keys)` (manifest invariant) |
| **Expected Result** | The manifest contains exactly the 19 connection/secret/source options with correct types and ranges; the 17 display settings are absent from the manifest; `options:` and `schema:` key sets are identical |
| **Verification Method** | Test (automated, `tests/test_options_channel.py`) |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-IFR-005: Network Port

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-IFR-005 |
| **Requirement** | IFR-005 |
| **Title** | Verify TCP port 5000 exposure |
| **Priority** | High |
| **Preconditions** | Add-on running |
| **Test Input** | Network port inspection |
| **Test Steps** | 1. Verify container exposes port 5000<br>2. Verify port mapping is configurable in HA UI<br>3. Send HTTP request to port 5000<br>4. Verify web interface responds<br>5. Verify ESP32 API endpoint responds on same port |
| **Expected Result** | Port 5000 is exposed and configurable; both web UI and API respond on this port |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-IFR-006: Calibration Photo Formats

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-IFR-006 |
| **Requirement** | IFR-006 |
| **Title** | The measurement endpoint accepts JPEG/PNG/WEBP/HEIF, the four corners in any order, and never writes the photos to disk |
| **Priority** | Medium |
| **Status** | Planned (2.9.0, `tests/test_calibration.py`) |
| **Preconditions** | A synthetic card rendered to each supported format |
| **Test Steps** | 1. POST a **JPEG** calibration photo to `/calibration/measure` → accepted and processed. <br>2. Repeat with **PNG**, **WEBP** and **HEIF** → each accepted. <br>3. POST a **non-image** / corrupt upload → refused with an actionable error (no crash). <br>4. POST the four corners in **each** of the 8 orderings → the card is still recognised (8 placements tried). <br>5. After a successful measure, assert **no** photo file appears in the data directory (SEC-005). |
| **Expected Result** | All four formats are accepted; corners work in any order; nothing is persisted except the derived values |
| **Verification Method** | Test (automated) |
| **Actual Result** | _Planned_ |
| **Status** | Not Executed — Planned |

---

### 3.4 Security Requirements Test Cases

#### TC-SEC-001: API Key Protection

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-SEC-001 |
| **Requirement** | SEC-001 |
| **Title** | Verify Immich API key protection |
| **Priority** | High |
| **Preconditions** | SUT running; API key configured |
| **Test Input** | Log output inspection; HTTP response inspection |
| **Test Steps** | 1. Configure API key via HA UI<br>2. Verify key is stored as environment variable `IMMICH_API_KEY`<br>3. Trigger operations that use the API key<br>4. Inspect logs for any occurrence of the API key<br>5. Inspect HTTP responses for API key leakage<br>6. Verify API key is not echoed in any output |
| **Expected Result** | API key is only in environment variable; key does not appear in logs or HTTP responses |
| **Verification Method** | Inspection |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-SEC-002: Container Isolation

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-SEC-002 |
| **Requirement** | SEC-002 |
| **Title** | Verify Docker container isolation |
| **Priority** | High |
| **Preconditions** | Container running |
| **Test Input** | Docker inspect; security audit |
| **Test Steps** | 1. Run `docker inspect` on container<br>2. Verify `Privileged` is false<br>3. Verify user is not root (check `User` field)<br>4. Verify no unnecessary capabilities are granted<br>5. Verify container uses Home Assistant base image |
| **Expected Result** | Container runs without privileged access; non-root user context is used |
| **Verification Method** | Inspection |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-SEC-003: Input Validation

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-SEC-003 |
| **Requirement** | SEC-003 |
| **Title** | Verify configuration input validation |
| **Priority** | High |
| **Preconditions** | SUT running |
| **Test Input** | Invalid configuration values |
| **Test Steps** | 1. Submit rotation_angle=45 (invalid)<br>2. Verify request is rejected with HTTP error<br>3. Submit color_enhance=5.0 (out of range)<br>4. Verify request is rejected<br>5. Submit wakeup_interval=10 (below minimum)<br>6. Verify request is rejected<br>7. Verify HA supervisor validates against config.yaml schema |
| **Expected Result** | Invalid configurations are rejected with appropriate HTTP error codes; HA supervisor validates against schema |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-SEC-004: Network Communication

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-SEC-004 |
| **Requirement** | SEC-004 |
| **Title** | Verify network communication security |
| **Priority** | Medium |
| **Preconditions** | SUT running; Immich accessible via HTTP and HTTPS |
| **Test Input** | Network traffic analysis |
| **Test Steps** | 1. Configure Immich URL with HTTP<br>2. Verify communication succeeds<br>3. Configure Immich URL with HTTPS<br>4. Verify communication succeeds<br>5. Verify request timeouts prevent connection hanging<br>6. Verify no user credentials are transmitted<br>7. Verify only API key authentication is used |
| **Expected Result** | Both HTTP and HTTPS are supported; timeouts prevent hanging; no credentials transmitted; API key authentication only |
| **Verification Method** | Inspection |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-SEC-005: Calibration Photos Are Not Stored

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-SEC-005 |
| **Requirement** | SEC-005 |
| **Title** | Calibration photos are processed to bytes and never written to disk or logged; only the derived values persist |
| **Priority** | Medium |
| **Status** | Planned (2.9.0, `tests/test_calibration.py`) |
| **Preconditions** | SUT with an isolated `tmp_path` data directory |
| **Test Steps** | 1. Run a full calibration measure (one or more photos) against the isolated data dir. <br>2. Recursively list the data dir → **no** uploaded photo (jpg/png/webp/heif) is present. <br>3. Capture the logger output → no raw photo bytes / no photo file path is logged. <br>4. Assert only `calibration.json` (palette/dot_gain/measured_at/photos_used) is written. |
| **Expected Result** | No personal photo is stored or logged; only the derived calibration values are persisted |
| **Verification Method** | Test (automated) |
| **Actual Result** | _Planned_ |
| **Status** | Not Executed — Planned |

---

### 3.5 Performance Requirements Test Cases

#### TC-PER-001: Image Processing Throughput

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-PER-001 |
| **Requirement** | PER-001 |
| **Title** | Verify dithering performance on ARMv7 |
| **Priority** | Medium |
| **Preconditions** | ARMv7 hardware or emulator available; Cython module compiled |
| **Test Input** | 800x480 RGB image |
| **Test Steps** | 1. Load 800x480 RGB test image<br>2. Start timer<br>3. Process with Floyd-Steinberg dithering<br>4. Stop timer<br>5. Verify processing time is under 30 seconds<br>6. Repeat with Atkinson dithering<br>7. Verify processing time is under 30 seconds<br>8. Verify algorithm uses O(n) pixel iteration |
| **Expected Result** | Both dithering algorithms complete within 30 seconds on ARMv7; algorithms use O(n) iteration |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-PER-002: Concurrent Request Handling

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-PER-002 |
| **Requirement** | PER-002 |
| **Title** | Verify concurrent request capacity |
| **Priority** | Medium |
| **Preconditions** | SUT running with Gunicorn (2 workers x 2 threads) |
| **Test Input** | 4 concurrent HTTP requests |
| **Test Steps** | 1. Send 4 concurrent requests to different endpoints<br>2. Verify all 4 requests are handled<br>3. Verify no request fails due to capacity<br>4. Send 5 concurrent requests<br>5. Verify 5th request is queued (not rejected)<br>6. Verify image processing requests are serialized through worker pool |
| **Expected Result** | Up to 4 concurrent requests handled without degradation; additional requests are queued |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-PER-003: Config Reload Latency

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-PER-003 |
| **Requirement** | PER-003 |
| **Title** | Verify configuration hot-reload latency |
| **Priority** | Low |
| **Preconditions** | SUT running; watchdog monitoring active |
| **Test Input** | YAML file modification with timestamp |
| **Test Steps** | 1. Record current configuration value<br>2. Record timestamp T0<br>3. Modify config/config.yaml<br>4. Record timestamp T1 when modification is complete<br>5. Poll configuration until change is detected<br>6. Record timestamp T2 when change is visible<br>7. Calculate reload latency = T2 - T1<br>8. Verify latency is under 2 seconds |
| **Expected Result** | Configuration changes are applied within 2 seconds of YAML file modification |
| **Verification Method** | Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-PER-004: Correction-Table Build Time & Hot-Render Cost

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-PER-004 |
| **Requirement** | PER-004 |
| **Title** | A cold table build is bounded and runs at Apply time; a hot render adds only one vectorized LUT pass; the cache holds ≤ 4 tables |
| **Priority** | Medium |
| **Status** | Planned (2.9.0, `tests/test_calibration.py`) |
| **Preconditions** | The Cython module compiled; a measured palette + `dot_gain` |
| **Test Steps** | 1. Time a **cold** table build (4913 Cython dither calls + NumPy panel-mean + Gauss-Newton + smoothing) → within the bounded target (~5–15 s). <br>2. Assert the build is triggered at **Apply**, not on the first frame. <br>3. Time a **hot** render with the table cached → dominated by the existing dither plus a single vectorized trilinear LUT pass (no table rebuild). <br>4. Build 5 distinct keys → the LRU holds at most 4 (the oldest is evicted). |
| **Expected Result** | Cold build is bounded and off the hot path; hot render is near-zero overhead; the cache is bounded to 4 |
| **Verification Method** | Test (automated) |
| **Actual Result** | _Planned_ |
| **Status** | Not Executed — Planned |

#### TC-NFR-010: Web Security Headers

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-010 |
| **Requirement** | NFR-010 |
| **Title** | Verify Content Security Policy and Referrer Policy meta tags |
| **Priority** | Low |
| **Preconditions** | SUT running; Flask test client available |
| **Test Input** | GET / (settings page) |
| **Test Steps** | 1. Load settings page HTML<br>2. Verify Content-Security-Policy meta tag exists<br>3. Verify CSP restricts default-src to 'self'<br>4. Verify Referrer-Policy meta tag exists<br>5. Verify referrer-policy is 'strict-origin-when-cross-origin' |
| **Expected Result** | Both security meta tags present with correct values |
| **Verification Method** | Inspection, Test |
| **Actual Result** | _To be filled during execution_ |
| **Status** | Not Executed |

#### TC-NFR-011: Correction-Table Build Memory

| Attribute | Value |
|-----------|-------|
| **Test Case ID** | TC-NFR-011 |
| **Requirement** | NFR-011 |
| **Title** | The correction-table build is chunked (bounded memory) and the table is LRU-cached (≤ 4) |
| **Priority** | Medium |
| **Status** | Planned (2.9.0, `tests/test_calibration.py`) |
| **Preconditions** | The Cython module compiled; a measured palette + `dot_gain` |
| **Test Steps** | 1. Build a table and assert the panel-mean/Gauss-Newton step processes the 4913 patches in **chunks** (peak additional memory bounded, ~60 MB target / ~1 GB ceiling). <br>2. Assert the completed table is held in an **LRU** (≤ 4 entries) and a 5th key evicts the LRU entry. <br>3. Assert no single unbounded 4913×40×40×3 allocation is made. |
| **Expected Result** | The build stays within HA host memory limits and the working set is bounded |
| **Verification Method** | Analysis / Test (automated) |
| **Actual Result** | _Planned_ |
| **Status** | Not Executed — Planned |

---

## 4. Test Traceability Matrix

| Test Case ID | Requirement(s) | Verification Method | Status |
|-------------|---------------|-------------------|--------|
| TC-FR-001 | FR-001 | Test | Not Executed |
| TC-FR-002 | FR-002 | Test | Not Executed |
| TC-FR-003 | FR-003 | Test | Not Executed |
| TC-FR-004 | FR-004 | Test | Not Executed |
| TC-FR-005-RAW | FR-005 | Test | Not Executed |
| TC-FR-005-HEIC | FR-005 | Test | Not Executed |
| TC-FR-005-STD | FR-005 | Test | Not Executed |
| TC-FR-006 | FR-006 | Test | Not Executed |
| TC-FR-007 | FR-007 | Test | Not Executed |
| TC-FR-008 | FR-008 | Test | Not Executed |
| TC-FR-009 | FR-009 | Test | Not Executed |
| TC-FR-010-EXIF | FR-010 | Test | Executed — Passed (6 cases, 2026-11-17) |
| TC-FR-011 | FR-011 | Test | Not Executed |
| TC-FR-012 | FR-012 | Test | Not Executed |
| TC-FR-013-PRE | FR-013 | Test | Not Executed |
| TC-FR-013-OTF | FR-013 | Test | Not Executed |
| TC-FR-014 | FR-014 | Test | Not Executed |
| TC-FR-015 | FR-015 | Test | Not Executed |
| TC-FR-016 | FR-016 | Test | Not Executed |
| TC-FR-017-OK | FR-017 | Test | Not Executed |
| TC-FR-017-FAIL | FR-017 | Test | Not Executed |
| TC-FR-018 | FR-018 | Test | Not Executed |
| TC-FR-019 | FR-019 | Test | Not Executed |
| TC-FR-020-START | FR-020 | Test | Not Executed |
| TC-FR-020-HOT | FR-020 | Test | Not Executed |
| TC-FR-021 | FR-021 | Test | Executed — Passed (10 cases, 2026-11-15) |
| TC-FR-022 | FR-022 | Test | Not Executed |
| TC-FR-023 | FR-023 | Test | Not Executed |
| TC-FR-024 | FR-024 | Test | Not Executed |
| TC-NFR-001 | NFR-001 | Inspection, Test | Not Executed |
| TC-NFR-002 | NFR-002 | Inspection | Not Executed |
| TC-NFR-003 | NFR-003 | Test | Not Executed |
| TC-NFR-004 | NFR-004 | Test | Not Executed |
| TC-NFR-005 | NFR-005 | Inspection | Not Executed |
| TC-NFR-006 | NFR-006 | Test | Not Executed |
| TC-NFR-007 | NFR-007 | Analysis | Not Executed |
| TC-NFR-008 | NFR-008 | Test | Not Executed |
| TC-NFR-009 | NFR-009 | Inspection | Not Executed |
| TC-NFR-010 | NFR-010 | Inspection | Not Executed |
| TC-FR-025 | FR-025 | Test | Not Executed |
| TC-FR-026 | FR-026 | Test | Executed — Passed (9 cases, 2026-11-22) |
| TC-FR-027 | FR-027 | Test | Executed — Passed (5 cases, 2026-11-20) |
| TC-FR-028 | FR-028 | Test | Executed — Passed (10 cases + 1 live, 2026-11-20 / 2026-11-17) |
| TC-FR-029 | FR-029 | Test | Executed — Passed (9 cases + shared + 1 live, 2026-11-20 / 2026-11-17) |
| TC-FR-030 | FR-030 | Test | Executed — Passed (6 cases, 2026-11-20) |
| TC-FR-031 | FR-031 | Test | Executed — Passed (7 cases + 1 live, 2026-11-20 / 2026-11-17) |
| TC-FR-032 | FR-032 | Test | Executed — Passed (24 cases, 2026-11-20) |
| TC-FR-033 | FR-033 | Test | Executed — Passed (18 offline + 3 live cases, 2026-11-15) |
| TC-FR-034 | FR-034 | Test | Executed — Passed (6 cases, 2026-11-28) |
| TC-FR-035 | FR-035 | Test | Executed — Passed (4 cases, 2026-11-28) |
| TC-FR-036 | FR-036 | Test | Executed — Passed (3 offline + 1 Docker case, 2026-11-28) |
| TC-FR-037 | FR-037 | Test | Executed — Passed (4 offline cases in `tests/test_options_channel.py`, 2026-11-28) |
| TC-IFR-001 | IFR-001 | Test | Not Executed |
| TC-IFR-002 | IFR-002 | Test | Not Executed |
| TC-IFR-003 | IFR-003 | Test | Not Executed |
| TC-IFR-004 | IFR-004 | Test | Executed — Passed (automated in `tests/test_options_channel.py`, 2026-11-28) |
| TC-IFR-005 | IFR-005 | Test | Not Executed |
| TC-SEC-001 | SEC-001 | Inspection | Not Executed |
| TC-SEC-002 | SEC-002 | Inspection | Not Executed |
| TC-SEC-003 | SEC-003 | Test | Not Executed |
| TC-SEC-004 | SEC-004 | Inspection | Not Executed |
| TC-PER-001 | PER-001 | Test | Not Executed |
| TC-PER-002 | PER-002 | Test | Not Executed |
| TC-PER-003 | PER-003 | Test | Not Executed |
| TC-FR-038 | FR-038 | Test | Executed — Passed (Phase 1, 22 cases in `tests/test_calibration.py`, 2026-11-28) |
| TC-FR-039 | FR-039 | Test | Executed — Passed (Phase 2, in `tests/test_calibration.py`, 2026-11-28) |
| TC-FR-040 | FR-040 | Test | Executed — Passed (2.11.0; 2.11.1 non-PURE-panel regression + sRGB inverse; 2.11.2 brightness-extreme orientation key + non-blocking glare; 2.11.3 corner markers drawn + apply-to-all + glare-as-note, `tests/test_calibration.py`, 2026-12-02) |
| TC-FR-041 | FR-041 | Test | Executed — Passed (2.12.0: paths derive from the single `EPF_DATA_DIR`; backup endpoint returns a tarball; a saved value survives a container recreate, `tests/test_options_channel.py`) |
| TC-IFR-006 | IFR-006 | Test | Executed — Passed (Phase 1) |
| TC-NFR-011 | NFR-011 | Analysis, Test | Not Executed — Planned (Phase 2) |
| TC-SEC-005 | SEC-005 | Test | Executed — Passed (Phase 1) |
| TC-PER-004 | PER-004 | Test | Not Executed — Planned (Phase 2) |

---

## 5. Test Summary

### 5.1 Test Coverage

| Category | Requirements | Test Cases | Requirements Covered |
|----------|-------------|------------|----------------------|
| Functional | 39 | 44 | 39 — 100% |
| Non-Functional | 11 | 11 | 11 — 100% |
| Interface | 6 | 6 | 6 — 100% |
| Security | 5 | 5 | 5 — 100% |
| Performance | 4 | 4 | 4 — 100% |
| **Total** | **65** | **70** | **65 — 100%** |

> Counted from the §4 matrix on 2026-11-20 (v2.4.3b); it replaces the v2.0.0 numbers (45 / 53) that
> had drifted since. **Every requirement now has a documented test case** — FR-027 … FR-031 got
> **TC-FR-027 … TC-FR-031** in this revision. The FR row count (38) sits above the FR requirement
> count (33) because of the split **TC-FR-005** family (RAW / HEIC / STD) and the duplicated
> **TC-FR-025 / TC-FR-026** sections carried from the baseline, both kept as-is in the body (both now
> carrying the 2.5.0 zoom step, so the two copies stay identical). Matrix
> statuses are the v2.0.0 baseline except the rows explicitly re-baselined; actual results live in
> EPF-RPT-001.

### 5.2 Verification Method Distribution

| Method | Count |
|--------|-------|
| Test | 60 |
| Inspection | 7 |
| Inspection, Test | 1 |
| Analysis | 2 |
| **Total** | **70** |

> Counted from the §4 matrix on 2026-11-20 (v2.4.3b): the five new provider cases are automated, so
> Test goes 45 → 50.
>
> **Revision 2.5.0 (2026-11-22):** **TC-FR-026** gains step 9 — the in-page image zoom shared by the
> Dashboard previews and the Gallery — and its status is set to Executed — Passed (**9 cases**). No new
> test case ID; the catalogue keeps **33 FR / 10 NFR / 5 IFR / 4 SEC / 3 PER** and **60** cases. Results
> in EPF-RPT-001 (re-baselined for 2.5.0).
>
> **Revision 2.6.0 (2026-11-27):** adds **TC-FR-034** for **FR-034 (Frame Orientation)**: 6 automated
> cases in `tests/test_functional.py` (`TestFR034FrameOrientation`) — default, stored-state rendering,
> round trip, partial POST, the 400 guard and the pipeline differential. The catalogue now has
> **34 FR / 10 NFR / 5 IFR / 4 SEC / 3 PER** and **61** cases. Results in EPF-RPT-001 (re-baselined for
> 2.6.0).
>
> **Revision 2.6.6 / 2.6.8 (2026-11-28):** **TC-FR-034** is re-worded for the orientation-aware
> pipeline: 14 automated cases with marker images (portrait/portrait, landscape/landscape,
> mismatched orientation, square sources, `rotation_angle` additivity, the **always-800×480 buffer**
> guard for portrait mode and the landscape BMP==web-image case). Results in EPF-RPT-001 (re-baselined
> for 2.6.10).
>
> **Revision 2.6.9 / 2.6.10 (2026-11-28):** adds **TC-FR-035** for **FR-035 (Frame Flipped)**: 6
> automated cases in `tests/test_functional.py` (`TestFR035FrameFlipped`) — default, settings round
> trip, silent-POST keeps the value, the pipeline ignores the flip (the web preview is unchanged),
> the **frame buffer is rotated 180° while the web preview is not** (landscape), and in portrait mode
> the flip stacks on the 90° pre-rotation. The catalogue now has **35 FR / 10 NFR / 5 IFR / 4 SEC /
> 3 PER** and **62** cases. Results in EPF-RPT-001 (re-baselined for 2.6.10).
>
> **Revision 2.7.0 (2026-11-28):** adds **TC-FR-036** for **FR-036 (Header Pills Only –
> redundant dashboard view cards removed)**: 3 offline cases in `tests/test_ui_visual.py`
> (`TestDashboardStatusCards`) verifying the ComfyUI generation card is present and the removed
> View-card IDs do NOT reappear in the HTML, plus 1 Docker integration case in
> `tests/test_docker_integration.py` that asserts the same on the live container. The catalogue
> now has **36 FR / 10 NFR / 5 IFR / 4 SEC / 3 PER** and **63** cases.
>
> **Revision 2.8.0 (2026-11-28):** adds **TC-FR-037** for **FR-037 (Configuration Channel
> Separation)** and re-words **TC-IFR-004** to the 19-field schema: 4 automated cases in
> `tests/test_options_channel.py` (19 kept options present and typed, 17 display options absent,
> `options`/`schema` key sets identical, the legacy env seed path survives the schema trim). The
> catalogue now has **37 FR / 10 NFR / 5 IFR / 4 SEC / 3 PER** and **64** cases. Both rows are
> Executed — Passed (2026-11-28, EPF-RPT-001 §6.12).
>
> **Revision 2.9.0 (2026-11-28):** adds the **Panel Colour Calibration** test cases —
> **TC-FR-038** (measured palette drives both ditherers; default-off byte-identical; one-shot card
> via `/download`; remap guard; photos never stored), **TC-FR-039** (correction table: built once at
> Apply, LRU ≤ 4, deterministic, Floyd ≠ Atkinson, `strength=0` off-switch, single hot LUT pass),
> **TC-IFR-006** (JPEG/PNG/WEBP/HEIF + 8 corner orderings), **TC-NFR-011** (chunked build,
> bounded memory, LRU ≤ 4), **TC-SEC-005** (no photo persisted/logged) and **TC-PER-004** (bounded
> cold build, near-zero hot render). All are **Not Executed — Planned** (test code in
> `tests/test_calibration.py` not yet written). The catalogue now has **39 FR / 11 NFR / 6 IFR /
> 5 SEC / 4 PER** and **70** cases. The live (342 offline + 8 live) **pytest** count is unchanged
> until `tests/test_calibration.py` lands.

---

## 6. Defect Report Template

| Defect ID | Test Case ID | Description | Severity | Status | Resolution |
|-----------|-------------|-------------|----------|--------|------------|
| _To be filled during execution_ | | | | | |

**Severity Levels:**
- **Critical**: System crash, data loss, security vulnerability
- **Major**: Feature not working as specified, workaround available
- **Minor**: Cosmetic issue, minor deviation from specification
- **Trivial**: Typo, formatting issue

---

## 7. Approval

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Test Manager | EPF Project | 2025-11-08 | - |
| Quality Assurance | - | - | - |
| Project Lead | EPF Project | 2025-11-08 | - |

---

*Document generated from EPF-REQ-001 (Requirements Specification). All test cases are traceable to requirements defined in the parent document.*
