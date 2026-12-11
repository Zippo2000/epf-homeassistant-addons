# Requirements Specification (ASPICE SWE.1 / SYS.2)

**Project:** EPF Home Assistant Add-ons Repository  
**Document ID:** EPF-REQ-001  
**Version:** 2.8.0  
**Date:** 2026-11-28  
**Baseline:** Repository commit (main branch, working basis for **v2.8.0**; previous baseline v2.7.1)  
**Status:** Issued — **FR-037 (Configuration Channel Separation)** added (2.8.0): the manifest defines only connection/secret/source options; the 17 display/behaviour settings are owned by the settings page alone. **IFR-004** re-worded to the 19-field schema.

> **Revision 2.3.0 (2026-11-15):** adds **FR-032 (Preview Gallery History)** — the feature shipped in
> 2.2.0/2.2.1 and made configurable in 2.3.0 (`gallery_max_count`, `gallery_retention_days`). It was
> the only implemented feature without a requirement ID; the catalogue now has 32 FRs.
>
> **Revision 2.4.0 (2026-11-15):** adds **FR-033 (Named ComfyUI Workflow Selection)** — the list of
> named workflows with a selectable active entry on the settings page. The catalogue now has 33 FRs;
> the matching test case is **TC-FR-033** in EPF-TST-001.
>
> **Revision 2.4.2 (2026-11-17):** **FR-010** gains a global on/off switch (`date_overlay`, default
> enabled) that the settings page owns; the requirement text is re-worded accordingly and
> **TC-FR-010-EXIF** is extended with the switch cases (status set to Executed — Passed). No new
> requirement ID: the switch is a control on an existing requirement.
>
> **Revision 2.4.3 (2026-11-20):** **FR-032** is re-worded after the live finding of EPF-RPT-001 §6.3:
> gallery pruning now counts in **shots** (whole `original` + `processed` pairs) for both limits, so a
> shot can no longer be left as half a pair, and the pruner judges a shot by the same measure the
> reader sorts by. **FR-024** (the live preview directory, a single slot rather than a group) keeps
> the original per-pattern semantics — the two cleanups are deliberately different.
>
> **Revision 2.5.0 (2026-11-22):** **FR-026** gains clause (8), the in-page image zoom (one shared
> lightbox overlay behind the Dashboard previews and the Gallery thumbnails). No new requirement ID —
> it is a control on an existing requirement. **TC-FR-026** is extended accordingly in EPF-TST-001.
>
> **Revision 2.6.0 (2026-11-27):** adds **FR-034 (Frame Orientation)** — a top-level `frame_orientation`
> runtime setting (landscape = hardware-native, portrait = +90° pipeline rotation) that the settings
> page owns like the 2.4.2 date-stamp switch; invalid values are refused with HTTP 400, a POST without
> the field keeps the stored value, and the web previews mirror the wall orientation while the
> `original` preview stays unrotated. The settings page is re-designed in the same revision (sidebar
> layout, dark-navy default with a light alternative) under the existing FR-021/FR-026 controls — no
> other requirement changes. The catalogue now has 34 FRs; the matching test case is **TC-FR-034** in
> EPF-TST-001.
>
> **Revision 2.6.6 / 2.6.8 (2026-11-28):** **FR-034** is re-worded after field feedback (a portrait fox
> shown sideways): the pipeline auto-rotates a source **only when its orientation does not match the
> frame orientation and it is not square**, the output dimensions follow the frame orientation, and —
> because the firmware cannot display any other geometry — the **frame buffer stays 800×480 always**
> (portrait mode pre-rotates the content 90° CCW into the landscape buffer).
>
> **Revision 2.6.9 / 2.6.10 (2026-11-28):** adds **FR-035 (Frame Flipped)** — the panel can be
> physically mounted rotated 180°; the setting pre-rotates the **frame buffer alone** by 180° so it
> reads upright on the wall while the web preview keeps its normal orientation, so the dashboard and
> the physical frame match. The catalogue now has **35 FRs**; the matching test case is **TC-FR-035**
> in EPF-TST-001.
>
> **Revision 2.7.0 (2026-11-28):** adds **FR-036 (Header Pills Only)** — the three redundant
> dashboard view status cards (Health, Battery, Photo status) are removed; these metrics are
> displayed exclusively via the header pills in the status strip, which were already correctly
> live-updated. The ComfyUI generation card remains in the dashboard view. The removed View-card
> element IDs are guarded by tests to prevent regression. The catalogue now has **36 FRs**;
> the matching test case is **TC-FR-036** in EPF-TST-001.
>
> **Revision 2.8.0 (2026-11-28):** adds **FR-037 (Configuration Channel Separation)** — the
> manifest (`options:`/`schema:`) is trimmed to the 19 connection/secret/source options of the
> re-worded **IFR-004**; the 17 display/behaviour settings (`rotation_angle`, `color_enhance`,
> `contrast`, `dithering_strength`, `display_mode`, `image_order`, `dithering_method`,
> `date_overlay`, `frame_orientation`, `frame_flipped`, `gallery_max_count`,
> `gallery_retention_days`, `wakeup_interval`, `sleep_start_hour`, `sleep_start_minute`,
> `sleep_end_hour`, `sleep_end_minute`) are no longer add-on options and are owned by the
> settings page (runtime YAML) alone. The env/seed path is unchanged, so a legacy value in
> `options.json` still seeds the first start. The catalogue now has **37 FRs**; the matching test
> cases are **TC-FR-037** and the re-worded **TC-IFR-004** in EPF-TST-001.
>
> **Revision 2.11.0 (2026-11-30):** the **Panel Colour Calibration** feature is now **implemented
> and shipped** (2.9.0 Phase 1, 2.10.0 Phase 2, **2.11.0 FR-040**): **FR-038** (measured
> palette), **FR-039** (correction table + `calibrated_*` dither modes) and **FR-040** (geometric
> measurement — a framed / matted / rotated / perspective card located by its corners, auto or
> manual, fixing the old blind-resize 400) are all **Implemented / Executed-Passed**. The catalogue
> now has **41 FR / 11 NFR / 6 IFR / 5 SEC / 4 PER**.
>
> **Revision 2.13.0 (2026-12-11):** adds **FR-042 (Frame Firmware Co-location & Wire-Contract Pinning)** —
> the ESP32 frame firmware migrated from the sibling repo `Zippo2000/EPF/Arduino` into `firmware/`
> of this repository (original commit history preserved), its hex-token parser was extracted into the
> Arduino-free header `firmware/src/frame_parser.h` (the single copy shared with the host tests), and
> the server↔device wire contract is now pinned from **both** sides by independent test suites
> (`firmware/test/`, `tests/test_frame_contract.py`). The catalogue now has **42 FRs**; the matching
> test case is **TC-FR-042** in EPF-TST-001.

---

## 1. Introduction

### 1.1 Purpose
This document specifies the software requirements for the EPF (E-Paper Photo Frame) Home Assistant Add-on in accordance with ASPICE processes SWE.1 (Software Requirements Analysis) and SYS.2 (System Requirements Analysis). It serves as the single source of truth for functional, non-functional, interface, security, and performance requirements derived from the current codebase state.

### 1.2 Scope
The scope encompasses the single add-on `epf-eink-addon` within the repository, which provides a Flask-based server running inside a Home Assistant supervised Docker container. The server integrates with multiple image sources — **Immich** (photo management backend), **ComfyUI via Home Assistant** (AI image generation through HA service), and **ComfyUI Direct** (direct ComfyUI API) — processes images for 6-color E-Ink displays (800x480), and serves the processed data to ESP32-based hardware clients.

### 1.3 References
- ASPICE v3.1 Process Reference Model
- Home Assistant Add-on Specification v1.0
- Immich API v1.x
- Waveshare 7.3inch E-Paper (6-color) Datasheet
- ESP32 FireBeetle E Hardware Reference

### 1.4 Terminology and Abbreviations

| Term | Definition |
|------|-----------|
| EPF | E-Paper Photo Frame |
| Immich | Self-hosted photo management system |
| ESP32 | Espressif microcontroller with WiFi |
| E-Ink | Electrophoretic display technology |
| Dithering | Color quantization with error diffusion |
| Cython | Python-to-C compiler for performance optimization |
| HA | Home Assistant |
| Ingress | HA mechanism for embedding add-on web UI |
| ComfyUI | AI image generation server (Stable Diffusion frontend) |
| ImageProvider | Abstract base class defining the interface for image source implementations |
| Provider Factory | Pattern for creating the appropriate provider based on `image_source` configuration |
| Prompt Variable | Dynamic placeholder in ComfyUI prompts resolved at generation time (e.g., `{time_of_day}`) |
| ComfyUI | AI image generation server (Stable Diffusion frontend) |
| ImageProvider | Abstract base class defining the interface for image source implementations |
| Provider Factory | Pattern for creating the appropriate provider based on `image_source` configuration |
| Prompt Variable | Dynamic placeholder in ComfyUI prompts resolved at generation time (e.g., `{time_of_day}`) |

---

## 2. System Context

### 2.1 System Boundary
The EPF Add-on operates as a Home Assistant supervised Docker container. It communicates with:
- **Immich Server** (external, via HTTP REST API)
- **ComfyUI Server** (external, via HA ai_task service or direct HTTP API)
- **ESP32 E-Paper Frame** (external, via HTTP client requests)
- **Home Assistant Supervisor** (internal, via bashio config API and ingress routing)
- **NTP Server** (external, pool.ntp.org)

### 2.2 Actors

| Actor | Role | Interaction |
|-------|------|-------------|
| HA User | Administrator | Configures add-on via HA UI / Ingress web interface |
| ESP32 Client | Hardware consumer | Fetches processed images, reports battery voltage, receives sleep duration |
| Immich Server | Data provider | Supplies album metadata and original image assets via REST API |
| HA Supervisor | Runtime environment | Provides configuration values, lifecycle management, ingress routing |

---

## 3. Requirements Catalog

### 3.1 Functional Requirements (FR)

#### FR-001: Immich Album Retrieval
| Attribute | Value |
|-----------|-------|
| **ID** | FR-001 |
| **Title** | Fetch album list from Immich |
| **Priority** | High |
| **Description** | The system SHALL retrieve the list of albums from the configured Immich server using the `/api/albums` endpoint with the configured API key in the `x-api-key` header. |
| **Input** | Immich URL, API key |
| **Output** | JSON array of albums |
| **Verification** | Test |
| **Traceability** | `app.py:download route` |

#### FR-002: Album Asset Retrieval
| Attribute | Value |
|-----------|-------|
| **ID** | FR-002 |
| **Title** | Fetch assets from selected album |
| **Priority** | High |
| **Description** | The system SHALL retrieve all assets from the album matching the configured album name using the `/api/albums/{album_id}` endpoint. |
| **Input** | Album ID, API key |
| **Output** | JSON object with assets array |
| **Verification** | Test |
| **Traceability** | `app.py:download route` |

#### FR-003: Image Selection Strategy
| Attribute | Value |
|-----------|-------|
| **ID** | FR-003 |
| **Title** | Select image based on configured order |
| **Priority** | High |
| **Description** | The system SHALL select an image from the album based on the configured `image_order` setting: `random` selects a random unseen image; `newest` selects the most recent unseen image by EXIF date. When all images have been shown, the tracking file SHALL be reset and the cycle restarts. |
| **Input** | Asset list, tracking file, image_order config |
| **Output** | Single selected asset |
| **Verification** | Test |
| **Traceability** | `app.py:download route, prepare-photo route` |

#### FR-004: Image Download
| Attribute | Value |
|-----------|-------|
| **ID** | FR-004 |
| **Title** | Download original image from Immich |
| **Priority** | High |
| **Description** | The system SHALL download the original image asset from Immich using the `/api/assets/{asset_id}/original` endpoint. |
| **Input** | Asset ID, API key |
| **Output** | Binary image data |
| **Verification** | Test |
| **Traceability** | `app.py:download route` |

#### FR-005: RAW/DNG/HEIC Conversion
| Attribute | Value |
|-----------|-------|
| **ID** | FR-005 |
| **Title** | Convert non-standard image formats to RGB |
| **Priority** | High |
| **Description** | The system SHALL convert RAW formats (.raw, .dng, .arw, .cr2, .nef) to RGB using rawpy with camera white balance, and HEIC files to RGB using pillow-heif. Standard formats (JPEG, BMP) SHALL be opened directly. |
| **Input** | Binary image data, file extension |
| **Output** | PIL Image in RGB mode |
| **Verification** | Test |
| **Traceability** | `app.py:convert_raw_or_dng_to_jpg, convert_heic_to_jpg` |

#### FR-006: Image Scaling and Rotation
| Attribute | Value |
|-----------|-------|
| **ID** | FR-006 |
| **Title** | Scale and rotate image to E-Ink display dimensions |
| **Priority** | High |
| **Description** | The system SHALL rotate the image by the configured angle (0, 90, 180, 270 degrees), apply EXIF auto-transpose, and scale to 800x480 pixels using either `fit` (letterbox with white background) or `fill` (crop to fill) mode. This processing SHALL be performed by the Cython module `cpy.load_scaled`. |
| **Input** | PIL Image, rotation angle, display mode |
| **Output** | PIL Image at 800x480 |
| **Verification** | Test |
| **Traceability** | `cpy.pyx:load_scaled, app.py:scale_img_in_memory` |

#### FR-007: Color Enhancement
| Attribute | Value |
|-----------|-------|
| **ID** | FR-007 |
| **Title** | Apply color and contrast enhancement |
| **Priority** | Medium |
| **Description** | The system SHALL apply color enhancement (factor 0.0-2.0) and contrast enhancement (factor 0.0-2.0) to the scaled image using PIL ImageEnhance before dithering. |
| **Input** | Scaled image, color factor, contrast factor |
| **Output** | Enhanced PIL Image |
| **Verification** | Test |
| **Traceability** | `app.py:scale_img_in_memory` |

#### FR-008: Dithering (Floyd-Steinberg)
| Attribute | Value |
|-----------|-------|
| **ID** | FR-008 |
| **Title** | Apply Floyd-Steinberg dithering |
| **Priority** | High |
| **Description** | The system SHALL apply Floyd-Steinberg error diffusion dithering to reduce the image to the 6-color E-Ink palette (Black, White, Yellow, Red, Blue, Green) with configurable strength (0.0-1.0). Processing SHALL be performed by the Cython module `cpy.convert_image`. |
| **Input** | Enhanced image, dithering strength |
| **Output** | Dithered RGB numpy array (800x480x3) |
| **Verification** | Test |
| **Traceability** | `cpy.pyx:convert_image` |

#### FR-009: Dithering (Atkinson)
| Attribute | Value |
|-----------|-------|
| **ID** | FR-009 |
| **Title** | Apply Atkinson dithering |
| **Priority** | High |
| **Description** | The system SHALL apply Atkinson error diffusion dithering (error multiplied by 0.75, distributed to 6 neighboring pixels at 1/8 each) to reduce the image to the 6-color E-Ink palette with configurable strength (0.0-1.0). Processing SHALL be performed by the Cython module `cpy.convert_image_atkinson`. |
| **Input** | Enhanced image, dithering strength |
| **Output** | Dithered RGB numpy array (800x480x3) |
| **Verification** | Test |
| **Traceability** | `cpy.pyx:convert_image_atkinson` |

#### FR-010: Date Overlay
| Attribute | Value |
|-----------|-------|
| **ID** | FR-010 |
| **Title** | Overlay EXIF date on processed image |
| **Priority** | Medium |
| **Description** | If EXIF DateTimeOriginal or DateTime metadata is present and the global `date_overlay` setting is enabled (default: enabled), the system SHALL render the date in `YYYY-MM-DD` format as white text on a black rectangle in the bottom-right corner of the processed image. The setting is global — it is not part of any source section, applies to Immich, ComfyUI-via-HA and ComfyUI-direct alike, and is edited on the settings page (hot-reload, no restart). When no EXIF date exists in the file, no overlay SHALL be drawn whatever the setting says. |
| **Input** | Dithered image, EXIF datetime |
| **Output** | Image with date overlay |
| **Verification** | Test |
| **Traceability** | `app.py:scale_img_in_memory` |

#### FR-011: Preview Generation
| Attribute | Value |
|-----------|-------|
| **ID** | FR-011 |
| **Title** | Generate three preview versions |
| **Priority** | High |
| **Description** | The system SHALL save three versions of each processed image: (1) `latest_original.jpg` - unprocessed source resized to 800x480, (2) `latest_processed.jpg` - fully processed (rotated, enhanced, dithered), (3) `latest.bmp` - BMP format for ESP32 delivery. |
| **Input** | Original image, processed image |
| **Output** | Three files in photo directory |
| **Verification** | Test |
| **Traceability** | `app.py:save_three_previews` |

#### FR-012: Hex Format Conversion
| Attribute | Value |
|-----------|-------|
| **ID** | FR-012 |
| **Title** | Convert processed image to ESP32 hex format |
| **Priority** | High |
| **Description** | The system SHALL convert the processed BMP image to a comma-separated hex-encoded text format where each byte contains two 4-bit palette indices (high nibble = left pixel, low nibble = right pixel). The output SHALL be formatted as `text/plain` with filename `frame.txt`. |
| **Input** | BMP image |
| **Output** | BytesIO with comma-separated hex string |
| **Verification** | Test |
| **Traceability** | `app.py:convert_to_hex_format` |

#### FR-013: Image Delivery to ESP32
| Attribute | Value |
|-----------|-------|
| **ID** | FR-013 |
| **Title** | Serve processed image to ESP32 via /download |
| **Priority** | High |
| **Description** | The `/download` endpoint SHALL first check for a pre-prepared image with status `new`. If found, it SHALL serve the hex-encoded image and update status to `delivered`. If not found, it SHALL fetch and process a new image from Immich on-the-fly and serve it. |
| **Input** | HTTP GET request with optional batteryCap header |
| **Output** | Hex-encoded image file (frame.txt) |
| **Verification** | Test |
| **Traceability** | `app.py:download route` |

#### FR-014: Manual Photo Preparation
| Attribute | Value |
|-----------|-------|
| **ID** | FR-014 |
| **Title** | Manually prepare photo via /prepare-photo |
| **Priority** | Medium |
| **Description** | The `/prepare-photo` POST endpoint SHALL fetch an image from Immich, process it, save all three preview versions, and mark the status file as `new` for the next ESP32 download cycle. |
| **Input** | HTTP POST request |
| **Output** | JSON response with success status and asset_id |
| **Verification** | Test |
| **Traceability** | `app.py:prepare-photo route` |

#### FR-015: Preview Serving
| Attribute | Value |
|-----------|-------|
| **ID** | FR-015 |
| **Title** | Serve preview images via dedicated endpoints |
| **Priority** | Medium |
| **Description** | The system SHALL serve preview images via the following GET endpoints: `/preview-photo` (processed JPEG fallback), `/preview-original` (unprocessed JPEG), `/preview-processed` (dithered JPEG), `/preview-delivered` (last delivered JPEG). Each SHALL return 404 if the respective file does not exist. |
| **Input** | HTTP GET request |
| **Output** | JPEG image or JSON error |
| **Verification** | Test |
| **Traceability** | `app.py:preview routes` |

#### FR-016: Preview Status
| Attribute | Value |
|-----------|-------|
| **ID** | FR-016 |
| **Title** | Report preview photo status |
| **Priority** | Medium |
| **Description** | The `/preview-status` GET endpoint SHALL return a JSON object containing: `exists` (boolean), `status` (string: `new` or `delivered`), `timestamp` (Unix epoch), and `formatted_time` (human-readable). |
| **Input** | HTTP GET request |
| **Output** | JSON status object |
| **Verification** | Test |
| **Traceability** | `app.py:preview-status route` |

#### FR-017: Health Check
| Attribute | Value |
|-----------|-------|
| **ID** | FR-017 |
| **Title** | Provide health check endpoint |
| **Priority** | High |
| **Description** | The `/health` GET/HEAD endpoint SHALL ping the Immich server at `/api/server/ping` and return HTTP 200 with `{"status": "healthy", "immich": "connected"}` if successful, or HTTP 503 with `{"status": "degraded", "immich": "unreachable"}` if the ping fails. |
| **Input** | HTTP GET/HEAD request |
| **Output** | JSON health status |
| **Verification** | Test |
| **Traceability** | `app.py:health route, Dockerfile HEALTHCHECK` |

#### FR-018: Battery Status Reporting
| Attribute | Value |
|-----------|-------|
| **ID** | FR-018 |
| **Title** | Report battery status via API |
| **Priority** | Medium |
| **Description** | The `/api/battery-status` GET endpoint SHALL return the last reported battery voltage (received via `batteryCap` header on `/download`), calculated percentage, and timestamp. The last known value SHALL be retained indefinitely and SHALL NOT expire. A human-readable `formatted_timestamp` (YYYY-MM-DD HH:MM:SS) SHALL be included indicating when the reading was received. If no reading has been received yet, voltage SHALL be 0 and `formatted_timestamp` SHALL be null. |
| **Input** | HTTP GET request |
| **Output** | JSON with voltage, voltage_v, percentage, last_update, formatted_timestamp, age_seconds |
| **Verification** | Test |
| **Traceability** | `app.py:battery-status route` |

#### FR-019: Sleep Duration Calculation
| Attribute | Value |
|-----------|-------|
| **ID** | FR-019 |
| **Title** | Calculate ESP32 sleep duration |
| **Priority** | High |
| **Description** | The `/sleep` GET endpoint SHALL calculate the next wakeup time based on the configured `wakeup_interval` (30-1440 minutes), respecting the configured sleep time range (sleep_start to sleep_end). If the calculated next wakeup falls within the sleep range, the wakeup SHALL be deferred to the sleep end time. If the remaining sleep is less than 10 minutes, the next interval SHALL be skipped. |
| **Input** | HTTP GET request |
| **Output** | JSON with sleep_duration (ms), current_time, next_wakeup |
| **Verification** | Test |
| **Traceability** | `app.py:get_sleep_duration route` |

#### FR-020: Configuration Management
| Attribute | Value |
|-----------|-------|
| **ID** | FR-020 |
| **Title** | Manage configuration via HA and file watcher |
| **Priority** | High |
| **Description** | The system SHALL load configuration from Home Assistant via bashio environment variables at startup AND watch the `config/config.yaml` file for modifications using watchdog. Changes to the YAML file SHALL trigger a hot-reload of all configuration parameters without restarting the application. |
| **Input** | Environment variables, YAML file changes |
| **Output** | Updated global configuration |
| **Verification** | Test |
| **Traceability** | `app.py:ConfigFileHandler, run.sh` |

#### FR-021: Web Settings Interface
| Attribute | Value |
|-----------|-------|
| **ID** | FR-021 |
| **Title** | Provide web-based settings UI |
| **Priority** | High |
| **Description** | The root route `/` SHALL serve a responsive HTML settings page with: 3-column photo preview grid (delivered, original, processed), server connection fields (URL, album), display settings (rotation, display mode, image order, dithering method), image enhancement sliders (color, contrast, dithering strength), power management controls (sleep time range, wakeup interval), battery status display, dark/light theme toggle, and prepare new photo button. Form submission SHALL save configuration to YAML and trigger hot-reload. |
| **Input** | HTTP GET/POST request |
| **Output** | HTML page or redirect |
| **Verification** | Test |
| **Traceability** | `app.py:settings route, templates/settings.html` |

#### FR-022: Image Tracking
| Attribute | Value |
|-----------|-------|
| **ID** | FR-022 |
| **Title** | Track shown images to avoid repetition |
| **Priority** | Medium |
| **Description** | The system SHALL maintain a `tracking.txt` file that records the album name on the first line and all shown asset IDs on subsequent lines. When all images have been shown, the file SHALL be reset (keeping only the album name header). The tracking file SHALL have permissions set to 0o666. |
| **Input** | Asset IDs |
| **Output** | Updated tracking.txt |
| **Verification** | Test |
| **Traceability** | `app.py:load_downloaded_images, save_downloaded_image, reset_tracking_file` |

#### FR-023: NTP Time Synchronization
| Attribute | Value |
|-----------|-------|
| **ID** | FR-023 |
| **Title** | Perform daily NTP synchronization |
| **Priority** | Low |
| **Description** | The system SHALL run a background thread that synchronizes the system clock with `pool.ntp.org` daily at 04:00. Failed sync attempts SHALL be retried after 3600 seconds. The thread SHALL support graceful shutdown via a stop event signal. |
| **Input** | NTP server response |
| **Output** | System clock adjustment |
| **Verification** | Test |
| **Traceability** | `app.py:run_daily_ntp_sync, _ntp_stop_event` |

#### FR-024: Preview Cleanup
| Attribute | Value |
|-----------|-------|
| **ID** | FR-024 |
| **Title** | Automatic and manual preview file cleanup |
| **Priority** | Medium |
| **Description** | The system SHALL provide a cleanup function that removes stale preview files (latest_original_*.jpg, latest_processed_*.jpg, latest_delivered_*.jpg) based on two criteria: (1) age-based eviction for files older than 7 days, and (2) count-based eviction when more than 50 files match a pattern (oldest removed first). The cleanup SHALL be triggerable via POST `/cleanup-previews` endpoint and SHALL return the number of removed files. |
| **Input** | POST request to /cleanup-previews |
| **Output** | JSON response with files_removed count |
| **Verification** | Test |
| **Traceability** | `app.py:cleanup_old_previews, trigger_cleanup route` |

#### FR-025: Health Check Indicator
| Attribute | Value |
|-----------|-------|
| **ID** | FR-025 |
| **Title** | Visual Immich connection status in settings UI |
| **Priority** | Medium |
| **Description** | The settings web interface SHALL display a real-time health indicator showing the Immich server connection status. The indicator SHALL poll `/health` every 60 seconds and display a green dot for "Connected" and a red dot for "Disconnected". |
| **Input** | HEAD request to /health |
| **Output** | Visual status indicator in header |
| **Verification** | Test |
| **Traceability** | `app.py:health route, templates/settings.html` |

#### FR-026: UI Settings Improvements
| Attribute | Value |
|-----------|-------|
| **ID** | FR-026 |
| **Title** | Enhanced settings UI with cleanup, security, and robustness |
| **Priority** | Medium |
| **Description** | The settings web interface SHALL include: (1) a "Cleanup Old Previews" button that triggers POST `/cleanup-previews`, (2) Content-Security-Policy and Referrer-Policy meta tags, (3) dynamic copyright year via JavaScript `getFullYear()`, (4) Unicode HTML entities instead of emoji for cross-platform compatibility, (5) robust DOM access via `safeGet()` helper, (6) slider output elements with explicit `id` attributes, (7) polling intervals defined as named constants, and (8) **an in-page image zoom (2.5.0)** — one shared overlay that both the Dashboard previews and the Gallery thumbnails open, so clicking an image enlarges it in the page instead of handing the click to the browser (no new window/tab); the gallery anchors keep their `href` as the no-JS fallback. |
| **Input** | User interaction with settings page |
| **Output** | Updated UI with improved security and usability |
| **Verification** | Test |
| **Traceability** | `templates/settings.html` |

#### FR-027: Image Source Selection
| Attribute | Value |
|-----------|-------|
| **ID** | FR-027 |
| **Title** | Configurable image source selection |
| **Priority** | High |
| **Description** | The system SHALL provide a configurable `image_source` parameter allowing the user to select between `immich`, `comfyui_ha`, and `comfyui_direct` as the active image source via the web settings interface. The selection SHALL be persisted in the configuration file and SHALL determine which provider is used for all image fetch operations. The selection SHALL remain persistent across restarts until explicitly changed by the user. |
| **Input** | `image_source` config value via web UI dropdown |
| **Output** | Active provider selection affecting all image operations |
| **Verification** | Test |
| **Traceability** | `config.yaml:image_source`, `providers.py:create_provider`, `app.py:get_active_provider` |

#### FR-028: ComfyUI via Home Assistant Integration
| Attribute | Value |
|-----------|-------|
| **ID** | FR-028 |
| **Title** | AI image generation via Home Assistant |
| **Priority** | High |
| **Description** | When `image_source` is set to `comfyui_ha`, the system SHALL generate images by calling the Home Assistant `ai_task.generate_image` service. The service call SHALL use the required parameters `task_name`, `instructions`, and `entity_id` as defined by the ai_task integration schema. The system SHALL resolve prompt template variables in the `instructions` field at generation time. The HA service response SHALL contain a `service_response` object with a relative `url` field pointing to the generated image. The system SHALL download the image from HA, process it through the standard E-Ink pipeline (scaling, rotation, dithering, 6-color palette), and track it in the generation history. A daily generation counter SHALL enforce the configured limit and SHALL reset daily. |
| **Input** | Prompt template (→ instructions), task_name (fixed: "Image"), entity_id, HA API token, HA URL |
| **Output** | Generated image from HA ComfyUI integration, processed for E-Ink display |
| **Verification** | Test |
| **Traceability** | `providers.py:ComfyUIHAProvider`, `app.py:generation-status route` |

#### FR-029: ComfyUI Direct (Expert Mode)
| Attribute | Value |
|-----------|-------|
| **ID** | FR-029 |
| **Title** | Direct ComfyUI server integration |
| **Priority** | Medium |
| **Description** | When `image_source` is set to `comfyui_direct`, the system SHALL connect directly to a ComfyUI server API endpoint. It SHALL support custom workflow JSON, queue management, and progress polling. The system SHALL submit a workflow, poll for completion via the `/history/{prompt_id}` endpoint, and retrieve the generated image via the `/view` endpoint. A default workflow SHALL be provided if no custom workflow JSON is configured. Daily generation limits SHALL apply. |
| **Input** | ComfyUI server URL, workflow JSON (optional), prompt parameters |
| **Output** | Generated image from direct ComfyUI server, processed for E-Ink display |
| **Verification** | Test |
| **Traceability** | `providers.py:ComfyUIDirectProvider` |

#### FR-030: Prompt Template Variables
| Attribute | Value |
|-----------|-------|
| **ID** | FR-030 |
| **Title** | Dynamic prompt template variable resolution |
| **Priority** | Medium |
| **Description** | The system SHALL support dynamic prompt template variables in ComfyUI prompt configuration. Supported variables SHALL include: `{time_of_day}` (context-aware based on current hour), `{weather}` (random from predefined list), `{season}` (context-aware based on current month), `{day_of_week}` (current day name), `{month}` (current month name), and `{random_element}` (random from predefined list). Variables SHALL be resolved at generation time with context-appropriate values. Unknown variables SHALL be passed through unchanged. |
| **Input** | Prompt template string with variable placeholders |
| **Output** | Resolved prompt string with substituted values |
| **Verification** | Test |
| **Traceability** | `providers.py:resolve_prompt_variables, PROMPT_VARIABLES` |

#### FR-031: Generation Status API
| Attribute | Value |
|-----------|-------|
| **ID** | FR-031 |
| **Title** | Generation status endpoint |
| **Priority** | Medium |
| **Description** | The system SHALL provide a `/api/generation-status` GET endpoint that returns JSON with generation tracking information for ComfyUI sources. The response SHALL include: `source` (provider name), `count_today` (generations today), `max_per_day` (daily limit), and `last_generation` (timestamp of last generation). For non-ComfyUI sources, the endpoint SHALL return zeros. The generation history SHALL be persisted in a JSON file and SHALL survive restarts. |
| **Input** | HTTP GET request |
| **Output** | JSON response with generation status fields |
| **Verification** | Test |
| **Traceability** | `app.py:generation_status route`, `providers.py:GenerationTracker` |

---

#### FR-032: Preview Gallery History
| Attribute | Value |
|-----------|-------|
| **ID** | FR-032 |
| **Title** | Archived preview history for the gallery |
| **Priority** | Medium |
| **Description** | The system SHALL archive every prepared shot as a correlated pair (`original_<shot-id>.jpg`, `processed_<shot-id>.jpg`) under `photos/gallery/`, keyed by a sanitised shot id derived from the image-source identifier (fallback: timestamp + uuid). The gallery reader `/api/gallery-previews` SHALL group entries by shot id, sort newest first, report the number of shots, and return **relative** `./preview-file/...` URLs so the UI works behind Home Assistant ingress. Cleanup SHALL prune **per shot** — a shot is dropped whole, never half a pair — by count (option `gallery_max_count`, default 50 shots) and by age (option `gallery_retention_days`, default 7 days); a shot's age is the modification time of its newest member, the same measure the reader sorts by, so the pruner and the reader agree on what the limits mean. Both limits are add-on options, editable in the settings UI and hot-reloaded through the runtime YAML. Files in the gallery directory whose name carries no shot id are not gallery entries and are left alone. Cleanup SHALL never touch the live single-slot files (`latest.*`) used by the ESP32 hand-shake. |
| **Input** | POST /prepare-photo (archive hook), POST /cleanup-previews, GET /api/gallery-previews |
| **Output** | Archived pairs on disk; JSON list of shots grouped by id; cleanup returns removed-file count |
| **Verification** | Test |
| **Traceability** | `app.py:_shot_id, _gallery_dir, _archive_previews, gallery_previews, cleanup_gallery, _gallery_groups, _cleanup_previews_per_shot`, `templates/settings.html (Gallery tab)`, `tests/test_gallery_history.py` |

#### FR-033: Named ComfyUI Workflow Selection

| Attribute | Value |
|-----------|-------|
| **ID** | FR-033 |
| **Title** | Named ComfyUI workflows with a selectable active entry |
| **Priority** | Medium |
| **Description** | The system SHALL keep a list of named ComfyUI workflows in the runtime YAML (an entry is `name` plus optional `api_json`, prompt, negative prompt, node mapping and sampling values) together with the selection of the active entry. The settings page SHALL render a dropdown — the built-in graph plus one entry per named slot — and SHALL rebuild the list from the form on save, applying the choice without a restart (hot-reload). An entry's own values SHALL win over the global prompt/dimension/seed settings, and everything left unset SHALL keep the pre-2.4.0 behaviour (the single `comfyui_workflow_json` field, then the built-in graph). Only **API-format** graphs may be stored: a graph in ComfyUI's default UI format SHALL be refused at save time with an actionable message, names SHALL be unique and reasonably short, and the list size SHALL be bounded. A selection whose entry has disappeared SHALL fall back to the built-in graph and log a warning instead of failing the generation. Prompt injection SHALL honour explicit node mapping (`prompt_node`/`prompt_input`, `negative_node`/`negative_input`, `seed_node`) before the generic `CLIPTextEncode` scan. |
| **Input** | Settings form (`active_workflow` + slots `wf_1..4_*`), runtime YAML `comfyui.workflows` / `comfyui.active_workflow`, seed-only add-on options `comfyui_workflows` (JSON array) / `comfyui_active_workflow` |
| **Output** | The selected graph submitted to `POST /prompt`; the workflow named in the log; per-entry prompt and sampling applied |
| **Verification** | Test |
| **Traceability** | `providers.py:ComfyUIDirectProvider (active_entry/_effective/_inject/_build_workflow)`, `app.py:parse_workflow_slots`, `templates/settings.html` (workflow card), `tests/test_providers.py::TestComfyUIWorkflowSelection`, `tests/test_functional.py::TestFR033WorkflowSelection`, `tests/test_live.py` (TC-L09/L10) |

#### FR-034: Frame Orientation (Landscape / Portrait)

| Attribute | Value |
|-----------|-------|
| **ID** | FR-034 |
| **Title** | The frame may hang landscape or portrait; the pipeline and the previews follow |
| **Priority** | Medium |
| **Description** | The system SHALL support a top-level runtime setting `frame_orientation` with the values `landscape` (default, the hardware-native orientation of the Waveshare 7.3″ Spectra-6 panel) and `portrait`. **Orientation-aware auto-rotation:** the pipeline SHALL add 90° (counter-clockwise, PIL semantics) to the stored `rotation_angle` **only** when the source image's orientation after EXIF auto-transpose does not match the frame orientation and the source is not square — a portrait photo on a portrait frame stays upright, a landscape photo on a portrait frame is turned to stand upright. The processed web image SHALL follow the frame orientation (`800×480` landscape, `480×800` portrait). **The frame buffer (`latest.bmp`) SHALL always be 800×480** — the fixed geometry the firmware can display: in portrait mode its content is the viewer-oriented image pre-rotated 90° (CCW), which the hung panel's physical rotation brings back upright. The settings page SHALL render a select for the orientation (a POST that omits the field keeps the stored value) and SHALL refuse any other value with HTTP 400 (same convention as `rotation`). The value is seeded from the add-on option `frame_orientation` (env `FRAME_ORIENTATION`) on first start and is otherwise owned by the runtime YAML — the same two-channel contract as `date_overlay`. |
| **Input** | Settings form (`frame_orientation`), runtime YAML `frame_orientation`, seed-only add-on option `frame_orientation` |
| **Output** | The viewer-oriented processed image (dimensions follow the frame orientation); the frame buffer, always 800×480 with the portrait pre-rotation applied; the settings page showing the stored value |
| **Verification** | Test |
| **Traceability** | `app.py` (`_target_dimensions`, `_source_orientation`, `_needs_auto_rotation`, `scale_img_in_memory`, `save_three_previews`, POST handler), `cpy.pyx:load_scaled`, `run.sh`, `config.yaml`, `templates/settings.html`, `tests/test_functional.py::TestFR034FrameOrientation` |

#### FR-035: Frame Flipped (180° Mounting Compensation)

| Attribute | Value |
|-----------|-------|
| **ID** | FR-035 |
| **Title** | A panel mounted rotated 180°: compensate the frame picture, keep the preview |
| **Priority** | Medium |
| **Description** | The system SHALL support a top-level runtime setting `frame_flipped` (default `false`, seeded from the add-on option `frame_flipped` / env `FRAME_FLIPPED`). When enabled, the **frame buffer alone** SHALL be pre-rotated 180° (stacking on the portrait 90° pre-rotation where applicable) so a panel installed rotated 180° shows the picture upright. The web preview (`latest_processed.jpg`) and the shared image pipeline SHALL **not** be rotated by this setting, so the dashboard keeps its normal orientation and the dashboard and the physical frame show the same orientation. The settings page SHALL render a No/Yes select in the Frame & Rotation card (a POST that omits the field keeps the stored value; the reset-to-default action sets it to No). |
| **Input** | Settings form (`frame_flipped`), runtime YAML `frame_flipped`, seed-only add-on option `frame_flipped` |
| **Output** | The 800×480 frame buffer with the extra 180° pre-rotation; the unchanged web preview; the settings page showing the stored value |
| **Verification** | Test |
| **Traceability** | `app.py` (`save_three_previews`, DEFAULT_CONFIG, `update_app_config`, POST handler), `run.sh`, `config.yaml`, `templates/settings.html`, `tests/test_functional.py::TestFR035FrameFlipped` |

#### FR-036: Dashboard Status Cards are Live-Updated

| Attribute | Value |
|-----------|-------|
| **ID** | FR-036 |
| **Title** | Health, Battery and Photo status are displayed exclusively via the header pills; no redundant dashboard view cards |
| **Priority** | Medium |
| **Description** | The settings page status strip (header pills: `healthText`, `batteryPercentageHeader` + `batteryVoltageHeader` + `batteryTimestampHeader`, `deliveredAtTime`) is the sole UI surface for Health, Battery and Photo status. The dashboard view SHALL NOT contain redundant status cards for these three metrics. The ComfyUI generation card (`generationInfo`) remains in the dashboard view as it has no header-pill equivalent. The removed View-card element IDs (`healthText2`, `healthTime2`, `batteryPercentage`, `batteryVoltage`, `photoStatus`, `photoStatusTime`) SHALL NOT reappear in the HTML. |
| **Input** | `GET /health`, `GET /api/battery-status`, `GET /preview-status` (existing endpoints, unchanged) |
| **Output** | Header pills updated by the existing polling functions; no dashboard view cards for the three metrics |
| **Verification** | Test |
| **Traceability** | `templates/settings.html` (header pills only; `status-grid` contains `generationInfo` only), `tests/test_ui_visual.py::TestDashboardStatusCards`, `tests/test_docker_integration.py::TestDockerStatusCards` |

#### FR-037: Configuration Channel Separation (Manifest = Connection Only)

| Attribute | Value |
|-----------|-------|
| **ID** | FR-037 |
| **Title** | The manifest defines only connection, secrets and source options; display settings are owned by the settings page |
| **Priority** | High |
| **Description** | The add-on SHALL separate its configuration channels at the "how to connect" vs "what to show how" boundary. **(1)** The manifest (`options:`/`schema:` in `config.yaml`) SHALL define only the 19 fields of IFR-004: the source selection, the credentials and endpoints of all three sources (Immich, ComfyUI via HA, ComfyUI direct), the seed parameters of the built-in ComfyUI workflow and of the named-workflow list, and `log_level`. **(2)** The 17 display/behaviour settings — `rotation_angle`, `color_enhance`, `contrast`, `dithering_strength`, `display_mode`, `image_order`, `dithering_method`, `date_overlay`, `frame_orientation`, `frame_flipped`, `gallery_max_count`, `gallery_retention_days`, `wakeup_interval`, `sleep_start_hour`, `sleep_start_minute`, `sleep_end_hour`, `sleep_end_minute` — SHALL **not** be defined in `options:` or `schema:`; the settings page (runtime YAML) SHALL be their single editing channel, taking effect by hot-reload without an add-on restart. **(3)** Removing a field from the schema SHALL NOT change the env/seed path: a legacy field present in `options.json` (manually set or stored by an older version) SHALL still seed the runtime YAML on the first start, and `run.sh`/`app.py` keep reading the matching environment variables. **(4)** The keys of `options:` and `schema:` SHALL be identical sets (manifest invariant). The existing secrets contract is unchanged: `immich_api_key` and `ha_api_token` are read from the options only and never written to the runtime YAML. |

#### FR-038: Panel Colour Calibration (Measured Palette)

| Attribute | Value |
|-----------|-------|
| **ID** | FR-038 |
| **Title** | The add-on measures the six panel colours per panel and dithers against the measured palette (opt-in) |
| **Priority** | High |
| **Status** | Implemented (2.9.0) |
| **Description** | The system SHALL support an optional, per-panel **calibration** that replaces the static, hand-tuned colour reference with one **measured from the user's own panel**, without changing the firmware or the wire format. A global, source-independent runtime-YAML switch `calibration.on` (default `false`, seeded **only** by the settings page — **no** add-on option, per FR-037) controls it; when off the pipeline SHALL be **byte-identical** to the uncalibrated default (the tuned `epd_colors`/`palette` remain the dithering and repack reference). When on, the ditherer SHALL compare each pixel against the **measured 6-colour palette** and the repack SHALL use that same palette, so the wire colour-codes {0,1,2,3,5,6} (slot 4 unused) are **unchanged** and only the per-pixel decision thresholds move. The measured palette SHALL keep the fixed 6-colour order (`black, white, yellow, red, blue, green`) and SHALL work for **both** the Floyd-Steinberg and the Atkinson algorithm (the palette is algorithm-independent). **Measurement flow:** (1) the settings page may request `POST /calibration/card`, which makes the **next** `/download` poll return a one-shot **3×3 calibration card** (six solid colour cells + three checkerboard cells, 800×480, repacked through the existing hex/repack path) and then clears the flag; (2) the user photographs the card and uploads one or more photos (JPEG/PNG/WEBP/HEIF, IFR-006) with the four card corners marked (any order); (3) the server detects the card, computes per-cell median colours and a `dot_gain` (from the checkerboards), combines multiple photos by **median** and **rejects outliers** (≥ `OUTLIER`), returning a per-photo report (unrecognised / overexposed / too_dark / glare / unexpected); (4) `POST /calibration/apply` stores the result and `POST /calibration/reset` deletes it. The stored values (palette, `dot_gain`, `measured_at`, `photos_used`) live in a per-panel `calibration.json` in the git-ignored `config/` bind-mount. The uploaded photos SHALL be processed to bytes and **never stored** (SEC-005). A stored calibration SHALL be hot-reloaded through the watchdog (no add-on restart). |
| **Input** | Settings-page actions; `POST /calibration/card`, `POST /calibration/measure` (photos + corners), `POST /calibration/apply`, `POST /calibration/reset`, `GET /calibration`; runtime YAML `calibration.on` / `calibration.palette` / `calibration.dot_gain` / `calibration.measured_at` / `calibration.photos_used` |
| **Output** | The per-panel `calibration.json`; the dithered frame that uses the measured palette for both algorithms; the one-shot calibration card served via `/download` |
| **Verification** | Test |
| **Traceability** | `app.py` (calibration routes, `active_palette`, `/download` card branch), `calibration.py` (port: storage, `open_photo`, `measure`), `cpy.pyx` (additive `palette` parameter), `templates/settings.html` (calibration card), `tests/test_calibration.py` |

#### FR-039: Calibration Correction Mode (Correction Table + dot_gain)

| Attribute | Value |
|-----------|-------|
| **ID** | FR-039 |
| **Title** | An optional per-pixel input pre-correction (correction table) with the dot_gain edge model, for Floyd and Atkinson |
| **Priority** | Medium |
| **Status** | Implemented (2.10.0) |
| **Description** | Building on FR-038 (measured palette + `dot_gain`), the system SHALL provide additive dither **modes** `calibrated_floyd` and `calibrated_atkinson` that add a **per-pixel input pre-correction** so the panel shows correct **hue/chroma** (not just lightness), plus the **dot_gain edge model** (white↔colour dot leakage). For a chosen `(method, strength, palette, dot_gain, chroma, warmth, tint)` the system SHALL **pre-build a correction table**: forward-dither a 17³ grid of 40×40 patches with the **matching** Cython ditherer, model the panel's shown colour in CIELAB (chunked, memory-bounded, NFR-011), then invert with a damped **Gauss-Newton** and smooth the table. The table SHALL be built **once at Apply time** (not lazily at first frame) and held in a **bounded LRU cache** (max 4 entries). At render, the incoming image SHALL be pre-corrected by a single vectorized trilinear LUT call (`corrected = img + strength·(trilinear(table, img) − img)`) before the measured-palette dither, then repacked through the existing hex/repack path. Atkinson SHALL have its **own** table (matching Atkinson forward dither) so the default Atkinson path can also use it. With no table built (or `strength=0`) the mode SHALL fall back to FR-038 (measured palette only). |
| **Input** | Dither-mode selection (`calibrated_floyd`/`calibrated_atkinson`); the calibration data of FR-038; correction parameters (`strength`, `chroma`, `warmth`, `tint`) |
| **Output** | The LRU-cached correction table; the pre-corrected, dithered frame |
| **Verification** | Test |
| **Traceability** | `app.py` (table build/apply, LRU cache), `calibration.py` (NumPy Gauss-Newton port: `_panel_mean`, `_build_*_table`, `_trilinear`, `_lab`, `_smooth_table`), `cpy.pyx` (forward dither), `templates/settings.html` (correction card), `tests/test_calibration.py` |

---

#### FR-040: Geometric Calibration Measurement (framed / matted / perspective card)

| Attribute | Value |
|-----------|-------|
| **ID** | FR-040 |
| **Title** | Locate the calibration card geometrically in a photo (auto or manual corners) so a framed / matted / rotated / perspective card measures correctly |
| **Priority** | High |
| **Status** | Implemented (2.11.0; refined 2.11.1) |
| **Description** | The measurement input of FR-038 SHALL no longer assume the card fills the photo and is axis-aligned (the prior blind-resize-to-card-size rejected any framed / matted / rotated / perspective photo with a 400). Instead, for each uploaded photo the system SHALL (a) auto-detect the card's four corners (best-effort, border-median background subtraction) **or** accept four **manually marked** corners (the guaranteed path), (b) compute the pure-NumPy 8-parameter homography (DLT, least-squares) from card-to-photo, (c) try all **8** placements of the 4 corners and select the correct one by a **colour-independent brightness-extreme key** — on any panel the **white** cell is the brightest and the **black** cell the darkest solid region, and only the correctly-oriented placement satisfies both at once, so orientation (rotation **and** left-right mirror) is fixed independent of the panel's actual colours, not by a CIELAB fit to the PURE reference (2.11.2; the 2.11.1 checkerboard-frequency key is superseded — it breaks under a real photo's measurement blur) —, (d) sample each of the **six** reference cells (3×3 card: black · white · yellow / red · blue · green in the top two rows; three checkerboards in the bottom row feed `dot_gain`) in its homography-mapped **central core** (40 % of the cell, so a partially covered edge still reads), and (e) reject a photo with a plain-English problem token when the reference **white** is clipped (> 0.98), too dim (< 0.20 on a real panel), glary (cell spread > 0.22, a **non-blocking** warning — the median is robust to a glare spot), or the CIELAB recognition exceeds 75.0 (a real panel legitimately sits ~50 from PURE). The reported palette SHALL be the **median** of the usable photos with a per-colour CIELAB outlier pass (drift > 8.0), expressed in **sRGB** (not linear light) via the correct linear→sRGB inverse (threshold 0.0031305, 2.11.1 — a shared threshold corrupted every dark channel). A photo with corners given SHALL be read from those corners directly (no auto-detect attempt). The card SHALL support **HEIF** (via `pillow-heif`), EXIF orientation, and down-scale to 1600 px (no upscaling). All five build architectures SHALL remain supported (pure NumPy; no OpenCV / Numba) and there SHALL be **no firmware / wire change** (colour codes `{0,1,2,3,5,6}`). The **manual-corner fallback** (the guaranteed path) SHALL **visually confirm** the four clicked corners on the photo and SHALL **apply them to all photos by default** (the same framed card, with an opt-out); a **non-blocking** warning (e.g. glare behind glass) SHALL be surfaced per photo as a soft **note** ("OK – note: …"), not as a blocking error (2.11.3). |
| **Input** | 3..8 photos of the card (JPEG / HEIC); optionally per-photo `[x,y]×4` manual corners |
| **Output** | Per-photo usable/problem status; the measured sRGB 6×3 palette; per-photo coverage / recognition diagnostics |
| **Verification** | Test |
| **Traceability** | `calibration.py` (`_homography`, `_auto_corners`, `_cells`, `_read_photo`, `_median_palette`, `open_photo`), `app.py` (`/calibration/measure` optional `corners`), `templates/settings.html` (per-photo status, PROBLEM_TEXT, manual-corner modal), `tests/test_calibration.py` (geometry + field-photos acceptance) |

#### FR-041: Persistent Data Directory (settings + calibration survive update / reinstall)

| Attribute | Value |
|-----------|-------|
| **ID** | FR-041 |
| **Title** | All add-on state (runtime config, calibration, previews) lives in a single, Home Assistant-persisted data directory so it survives an add-on update and a reinstall |
| **Priority** | High |
| **Status** | Implemented (2.12.0) |
| **Description** | Historically every persistent file (the runtime `config.yaml`, `calibration.json`, and the `photos/` previews) lived in the container's **ephemeral** working dir (`/app`); because the base image declares no volume and the supervisor does not bind-mount `/app`, an add-on **update/reinstall** recreated the container from the image and silently **reset all user settings** (most visibly the Frame & Orientation options, FR-028/FR-029). The system SHALL therefore store all persistent state under a **single data root** (`$EPF_DATA_DIR`) that is the Home Assistant supervisor's **bind-mounted** add-on data folder: `run.sh` SHALL **auto-detect** that mount (first of a candidate list that is a real mount point in `/proc/mounts`), honour the **`data_dir` add-on option** (set in the HA UI, priority over auto-detect) and the `EPF_DATA_DIR` environment, and fall back to the working dir in a bare container (back-compat). The runtime YAML (`config_path`), the calibration file (`calibration.json`, same dir), and the previews (`photos/`) SHALL all derive from that root, so **no per-file path is left behind in the image layer**. On every settings save and calibration apply the runtime YAML + calibration SHALL be **backed up** into a `backup/` subdir (non-fatal), the app SHALL **self-heal** (restore the YAML from that backup if it is missing on start), and a **`GET /settings/backup`** endpoint SHALL serve a `.tar.gz` of `config.yaml` + `calibration.json` for an off-container backup. The **Frame & Orientation** values (and every other display setting, FR-037) remain owned by the runtime YAML and SHALL be **recovered from the persisted data root** on start — not promoted to add-on options. |
| **Input** | The `data_dir` add-on option (optional); the HA supervisor bind-mount; the existing display settings |
| **Output** | State files written under the persisted data root; a restorable `backup/` copy; a downloadable settings `.tar.gz` |
| **Verification** | Test (paths derive from the data root; backup endpoint returns a tarball) + field (a saved value survives a container recreate against the same mount) |
| **Traceability** | `run.sh` (data-dir detection + `data_dir` option), `app.py` (`_data_root`, `backup_settings`, `restore_from_backup`, `/settings/backup`), `config.yaml` (`data_dir` option), `tests/test_options_channel.py` (`TestPersistentDataDir`), `README.md` |

---

#### FR-042: Frame Firmware Co-location & Wire-Contract Pinning

| Attribute | Value |
|-----------|-------|
| **ID** | FR-042 |
| **Title** | The ESP32 frame firmware lives in this repository, and the server↔device wire contract is pinned from both sides by independent tests |
| **Priority** | Medium |
| **Status** | Implemented (2.13.0) |
| **Description** | The repository SHALL contain the frame firmware under `firmware/` (migrated 2026-12-11 from `Zippo2000/EPF/Arduino`, which becomes a legacy archive; the original six commits are preserved via a history-filtered merge). The tokenization state machine of the `/download` hex stream SHALL exist in exactly one Arduino-free copy — `firmware/src/frame_parser.h` — which the sketch (`epd7in3e.ino :: processImageData`) and the host-side tests both compile, so the parser verified on the host **is** the parser running on the device. The wire contract SHALL be pinned independently from both sides: (a) **device side** — `firmware/test/test_frame_parser.cpp` (plain g++, no Arduino toolchain) pins delimiter semantics, chunk-boundary independence, end-of-stream flush, the legacy `};`-hazard (non-hex tail characters parse as a spurious `0x00` — the reason the server must never emit `};`), and a full 800×480 → 192 000-byte round trip against an independent reference packing; (b) **server side** — `epf-eink-addon/tests/test_frame_contract.py` pins `convert_to_hex_format()` against an independent NumPy reference (nearest-palette index, panel-LUT remap `>3 → +1`, high nibble = even column) and the exact serialization (uppercase hex, `XX,` tokens, `,\n` every 16 tokens, no trailing delimiter, no `};`). An optional cross-language check SHALL feed the real server output through the compiled `firmware/test/contract_check.cpp` binary and compare byte-for-byte (activated via the `EPF_CONTRACT_CHECK` environment variable). Any change to colour depth, packing, geometry or delimiters SHALL therefore land in firmware **and** add-on within one change, with both suites green. |
| **Input** | The migrated firmware tree; the add-on's `/download` serialization (`app.py :: convert_to_hex_format`) |
| **Output** | `firmware/` (canonical firmware home + `README.md` with the contract), host-testable parser header, two pinned test suites |
| **Verification** | Test (`firmware/run-tests.sh` green; `tests/test_frame_contract.py` green incl. the cross-language round trip when a compiled `contract_check` is provided) |
| **Traceability** | `firmware/` (sketch, `src/frame_parser.h`, `test/`, `run-tests.sh`, `README.md`), `epf-eink-addon/app.py` (`convert_to_hex_format`), `epf-eink-addon/tests/test_frame_contract.py` (`TestFR042FrameContract`), `ARCHITECTURE.md` |

---

### 3.2 Non-Functional Requirements (NFR)

#### NFR-001: Multi-Architecture Support
| Attribute | Value |
|-----------|-------|
| **ID** | NFR-001 |
| **Title** | Support multiple CPU architectures |
| **Priority** | High |
| **Description** | The add-on container SHALL be buildable and runnable on the following architectures: armhf, armv7, aarch64, amd64, i386. The base image SHALL be Debian Bookworm. |
| **Verification** | Inspection |
| **Traceability** | `config.yaml:arch, build.yaml, Dockerfile` |

#### NFR-002: Startup Behavior
| Attribute | Value |
|-----------|-------|
| **ID** | NFR-002 |
| **Title** | Application startup configuration |
| **Priority** | High |
| **Description** | The add-on SHALL start as an `application` type with `auto` boot mode, without init system (`init: false`), and with ingress enabled on port 5000. |
| **Verification** | Inspection |
| **Traceability** | `config.yaml` |

#### NFR-003: Container Health Monitoring
| Attribute | Value |
|-----------|-------|
| **ID** | NFR-003 |
| **Title** | Docker health check |
| **Priority** | High |
| **Description** | The container SHALL define a Docker HEALTHCHECK that polls `http://localhost:5000/health` every 30 seconds with a 10-second timeout, 60-second start period, and 3 retries. |
| **Verification** | Test |
| **Traceability** | `Dockerfile:HEALTHCHECK` |

#### NFR-004: Logging
| Attribute | Value |
|-----------|-------|
| **ID** | NFR-004 |
| **Title** | Structured logging |
| **Priority** | High |
| **Description** | The application SHALL log to stdout with format `%(asctime)s - %(name)s - %(levelname)s - %(message)s`. The log level SHALL be configurable via the `log_level` option (debug, info, warning, error) and defaults to INFO. |
| **Verification** | Test |
| **Traceability** | `app.py:logging configuration, run.sh` |

#### NFR-005: Gunicorn Production Server
| Attribute | Value |
|-----------|-------|
| **ID** | NFR-005 |
| **Title** | Production WSGI server |
| **Priority** | High |
| **Description** | The application SHALL be served by Gunicorn with 2 workers, 2 threads per worker, 120-second timeout, bound to 0.0.0.0:5000. |
| **Verification** | Inspection |
| **Traceability** | `run.sh` |

#### NFR-006: Response Time
| Attribute | Value |
|-----------|-------|
| **ID** | NFR-006 |
| **Title** | Image processing performance |
| **Priority** | Medium |
| **Description** | Image processing (scaling, enhancement, dithering) for an 800x480 image SHALL complete within the Gunicorn timeout of 120 seconds. The Cython module SHALL be used for all performance-critical image processing operations. |
| **Verification** | Test |
| **Traceability** | `cpy.pyx, run.sh:timeout 120` |

#### NFR-007: Memory Footprint
| Attribute | Value |
|-----------|-------|
| **ID** | NFR-007 |
| **Title** | Memory constraints |
| **Priority** | Medium |
| **Description** | The application SHALL operate within the memory constraints of typical Home Assistant host hardware. Image processing uses in-memory numpy arrays of size 800x480x3 (approximately 1.1 MB per array). |
| **Verification** | Analysis |
| **Traceability** | `cpy.pyx:EPD_W, EPD_H` |

#### NFR-008: Theme Support
| Attribute | Value |
|-----------|-------|
| **ID** | NFR-008 |
| **Title** | Web UI dark/light theme |
| **Priority** | Low |
| **Description** | The settings web interface SHALL support both light and dark themes with CSS custom properties. The theme preference SHALL be persisted in localStorage. |
| **Verification** | Test |
| **Traceability** | `templates/settings.html` |

#### NFR-009: Type Annotations
| Attribute | Value |
|-----------|-------|
| **ID** | NFR-009 |
| **Title** | Code type hints |
| **Priority** | Medium |
| **Description** | All public functions, class methods, and module-level variables in `app.py` SHALL have Python type annotations. The `from __future__ import annotations` directive SHALL be used for forward reference support. Type hints SHALL cover all parameters, return types, and global state variables using the `typing` module (Optional, Dict, Any, Set, Tuple, Callable, List). |
| **Verification** | Inspection |
| **Traceability** | `app.py` |

#### NFR-010: Web Security Headers
| Attribute | Value |
|-----------|-------|
| **ID** | NFR-010 |
| **Title** | Content Security Policy and Referrer Policy |
| **Priority** | Low |
| **Description** | The settings web interface SHALL include a Content-Security-Policy meta tag restricting sources to 'self' with inline styles/scripts allowed, and a Referrer-Policy meta tag set to 'strict-origin-when-cross-origin'. |
| **Verification** | Inspection |
| **Traceability** | `templates/settings.html` |

#### NFR-011: Correction-Table Build Memory

| Attribute | Value |
|-----------|-------|
| **ID** | NFR-011 |
| **Title** | The correction-table build stays within HA host memory limits |
| **Priority** | Medium |
| **Status** | Implemented (2.10.0) |
| **Description** | Building a correction table (FR-039) processes a 17³ grid of 40×40 dither patches (4913 patches). The panel-mean and Gauss-Newton work SHALL be **chunked** so peak additional memory is bounded (target ≤ ~60 MB, ~1 GB hard ceiling), and the completed table SHALL be LRU-cached (max 4) so the working set does not grow unbounded. The build SHALL run at Apply time, not in the per-frame hot path. |
| **Verification** | Analysis |
| **Traceability** | `calibration.py` (chunked `_panel_mean` / Gauss-Newton) |

---

### 3.3 Interface Requirements (IFR)

#### IFR-001: Immich REST API
| Attribute | Value |
|-----------|-------|
| **ID** | IFR-001 |
| **Title** | Immich API integration |
| **Priority** | High |
| **Description** | The system SHALL communicate with the Immich REST API using the following endpoints: `GET /api/albums` (list albums), `GET /api/albums/{id}` (get album assets), `GET /api/assets/{id}/original` (download image), `GET /api/server/ping` (health check). Authentication SHALL use the `x-api-key` header. All requests SHALL have a 10-30 second timeout. |
| **Protocol** | HTTPS/HTTP REST |
| **Verification** | Test |
| **Traceability** | `app.py:download, prepare-photo, health routes` |

#### IFR-002: ESP32 Client Interface
| Attribute | Value |
|-----------|-------|
| **ID** | IFR-002 |
| **Title** | ESP32 HTTP client interface |
| **Priority** | High |
| **Description** | The system SHALL serve ESP32 clients via HTTP on port 5000. The ESP32 SHALL send GET requests to `/download` and MAY include a `batteryCap` header with the current battery voltage in mV. The response SHALL be a `text/plain` file named `frame.txt` containing comma-separated hex-encoded pixel data. |
| **Protocol** | HTTP/1.1 |
| **Verification** | Test |
| **Traceability** | `app.py:download route` |

#### IFR-003: Home Assistant Ingress
| Attribute | Value |
|-----------|-------|
| **ID** | IFR-003 |
| **Title** | HA Ingress integration |
| **Priority** | High |
| **Description** | The add-on SHALL be accessible via Home Assistant Ingress on port 5000. The web UI SHALL function correctly when served under the `/api/hassio_ingress/` path prefix. The Flask app SHALL use ProxyFix middleware to handle reverse proxy headers. |
| **Protocol** | HTTP via HA proxy |
| **Verification** | Test |
| **Traceability** | `config.yaml:ingress, app.py:ProxyFix` |

#### IFR-004: Configuration Schema
| Attribute | Value |
|-----------|-------|
| **ID** | IFR-004 |
| **Title** | Home Assistant configuration schema |
| **Priority** | High |
| **Description** | The add-on SHALL define a configuration schema in `config.yaml` with **exactly the following 19 typed fields** — the channel boundary of FR-037 (connection / secrets / source, nothing else): `image_source` (list: immich|comfyui_ha|comfyui_direct), `immich_api_key` (str), `immich_url` (str), `album_name` (str), `ha_api_token` (str), `ha_url` (str?), `comfyui_prompt` (str?), `comfyui_negative_prompt` (str?), `comfyui_width` (int 256-2048?), `comfyui_height` (int 256-2048?), `comfyui_seed` (int -1..999999999?), `comfyui_max_generations` (int 1-200?), `comfyui_entity_id` (str?), `comfyui_direct_url` (str?), `comfyui_workflow_json` (str?), `comfyui_checkpoint` (str?), `comfyui_workflows` (str?), `comfyui_active_workflow` (str?), `log_level` (list: debug|info|warning|error). The 17 display/behaviour settings of FR-037 SHALL **not** appear in `options:` or `schema:`, and the keys of `options:` and `schema:` SHALL be identical sets. |
| **Protocol** | YAML |
| **Verification** | Inspection |
| **Traceability** | `config.yaml:schema` |

#### IFR-005: Network Port
| Attribute | Value |
|-----------|-------|
| **ID** | IFR-005 |
| **Title** | TCP port 5000 |
| **Priority** | High |
| **Description** | The add-on SHALL expose TCP port 5000 for both the web interface and the ESP32 API endpoint. The port mapping SHALL be configurable in the HA UI. |
| **Protocol** | TCP |
| **Verification** | Test |
| **Traceability** | `config.yaml:ports` |

#### IFR-006: Calibration Photo Formats

| Attribute | Value |
|-----------|-------|
| **ID** | IFR-006 |
| **Title** | Accepted calibration photo formats |
| **Priority** | Medium |
| **Status** | Implemented (2.11.0) |
| **Description** | The calibration measurement endpoint SHALL accept calibration photos as **JPEG, PNG, WEBP and HEIF** (the same set the image pipeline already supports), uploaded as multipart/form-data. The four card corners SHALL be provided as width/height fractions (0..1) in **any** order (the solver tries all 8 placements). Photos are processed to in-memory bytes and **never written to disk** (SEC-005). |
| **Protocol** | HTTP multipart/form-data |
| **Verification** | Test |
| **Traceability** | `calibration.py` (`open_photo`, `PHOTO_FORMATS`), `app.py` (`/calibration/measure` route) |

---

### 3.4 Security Requirements (SEC)

#### SEC-001: API Key Protection
| Attribute | Value |
|-----------|-------|
| **ID** | SEC-001 |
| **Title** | Immich API key handling |
| **Priority** | High |
| **Description** | The Immich API key SHALL be stored only as an environment variable (`IMMICH_API_KEY`) and SHALL NOT be logged, echoed, or exposed in any HTTP response. The key SHALL be provided exclusively through the Home Assistant configuration UI. |
| **Verification** | Inspection |
| **Traceability** | `run.sh, app.py` |

#### SEC-002: Container Isolation
| Attribute | Value |
|-----------|-------|
| **ID** | SEC-002 |
| **Title** | Docker container isolation |
| **Priority** | High |
| **Description** | The add-on SHALL run as an isolated Docker container with no privileged access. The container SHALL use a non-root user context as provided by the Home Assistant base image. |
| **Verification** | Inspection |
| **Traceability** | `Dockerfile` |

#### SEC-003: Input Validation
| Attribute | Value |
|-----------|-------|
| **ID** | SEC-003 |
| **Title** | Configuration input validation |
| **Priority** | High |
| **Description** | All configuration values SHALL be validated against the schema defined in `config.yaml` by the Home Assistant supervisor. The application SHALL additionally validate critical parameters (e.g., rotation angle must be in [0, 90, 180, 270]) before processing. Invalid configurations SHALL be rejected with appropriate HTTP error codes. |
| **Verification** | Test |
| **Traceability** | `config.yaml:schema, app.py:settings route` |

#### SEC-004: Network Communication
| Attribute | Value |
|-----------|-------|
| **ID** | SEC-004 |
| **Title** | Network communication security |
| **Priority** | Medium |
| **Description** | Communication with the Immich server SHALL support both HTTP and HTTPS. The system SHALL use request timeouts to prevent connection hanging. No user credentials SHALL be transmitted; only API key-based authentication SHALL be used. |
| **Verification** | Inspection |
| **Traceability** | `app.py:requests calls` |

#### SEC-005: Calibration Photos Are Not Stored

| Attribute | Value |
|-----------|-------|
| **ID** | SEC-005 |
| **Title** | Calibration photos are processed and discarded |
| **Priority** | Medium |
| **Status** | Implemented (2.9.0) |
| **Description** | Calibration photos uploaded for FR-038 SHALL be read into memory for the measurement and **SHALL NOT be written to disk** or logged in any persistent form; only the derived values (measured palette, `dot_gain`, `measured_at`, `photos_used`) are persisted in `calibration.json`. This keeps personal photographs (potentially of the user's home) out of the add-on's data directory. |
| **Verification** | Test |
| **Traceability** | `calibration.py` (`open_photo`/`measure` — no file write), `app.py` (`/calibration/measure` route) |

---

### 3.5 Performance Requirements (PER)

#### PER-001: Image Processing Throughput
| Attribute | Value |
|-----------|-------|
| **ID** | PER-001 |
| **Title** | Dithering performance |
| **Priority** | Medium |
| **Description** | The Cython-optimized dithering functions SHALL process an 800x480 RGB image within 30 seconds on ARMv7 hardware. The Floyd-Steinberg and Atkinson algorithms SHALL use O(n) pixel iteration with constant-space error diffusion. |
| **Verification** | Test |
| **Traceability** | `cpy.pyx:convert_image, convert_image_atkinson` |

#### PER-002: Concurrent Request Handling
| Attribute | Value |
|-----------|-------|
| **ID** | PER-002 |
| **Title** | Concurrent request capacity |
| **Priority** | Medium |
| **Description** | The Gunicorn server SHALL handle up to 4 concurrent requests (2 workers x 2 threads) without degradation. Image processing requests SHALL be serialized through the worker pool. |
| **Verification** | Test |
| **Traceability** | `run.sh:gunicorn` |

#### PER-003: Config Reload Latency
| Attribute | Value |
|-----------|-------|
| **ID** | PER-003 |
| **Title** | Configuration hot-reload latency |
| **Priority** | Low |
| **Description** | Configuration changes detected by the watchdog file observer SHALL be applied to the running application within 2 seconds of the YAML file modification. |
| **Verification** | Test |
| **Traceability** | `app.py:ConfigFileHandler` |

#### PER-004: Correction-Table Build Time & Hot-Render Cost

| Attribute | Value |
|-----------|-------|
| **ID** | PER-004 |
| **Title** | Correction-table build is bounded and off the hot path; the hot render is near-zero overhead |
| **Priority** | Medium |
| **Status** | Implemented (2.10.0) |
| **Description** | A cold correction-table build (FR-039: 4913 Cython dither calls over 40×40 patches + NumPy panel-mean + Gauss-Newton + smoothing) SHALL complete in a bounded time (target ~5–15 s) and SHALL happen at Apply time, never in the per-frame path. A **hot** render with a cached table SHALL add only a single vectorized trilinear LUT pass (negligible relative to the existing dither), and the LRU cache SHALL keep the working set to ≤ 4 tables. |
| **Verification** | Test |
| **Traceability** | `app.py` (Apply-time build, LRU), `calibration.py`, `cpy.pyx` |

---

## 4. Requirements Traceability Matrix

| Req ID | Source File(s) | Verification Method | Status |
|--------|---------------|---------------------|--------|
| FR-001 | app.py | Test | Implemented |
| FR-002 | app.py | Test | Implemented |
| FR-003 | app.py | Test | Implemented |
| FR-004 | app.py | Test | Implemented |
| FR-005 | app.py | Test | Implemented |
| FR-006 | app.py, cpy.pyx | Test | Implemented |
| FR-007 | app.py | Test | Implemented |
| FR-008 | cpy.pyx | Test | Implemented |
| FR-009 | cpy.pyx | Test | Implemented |
| FR-010 | app.py | Test | Implemented |
| FR-011 | app.py | Test | Implemented |
| FR-012 | app.py | Test | Implemented |
| FR-013 | app.py | Test | Implemented |
| FR-014 | app.py | Test | Implemented |
| FR-015 | app.py | Test | Implemented |
| FR-016 | app.py | Test | Implemented |
| FR-017 | app.py, Dockerfile | Test | Implemented |
| FR-018 | app.py | Test | Implemented |
| FR-019 | app.py | Test | Implemented |
| FR-020 | app.py, run.sh | Test | Implemented |
| FR-021 | app.py, settings.html | Test | Implemented |
| FR-022 | app.py | Test | Implemented |
| FR-023 | app.py | Test | Implemented |
| FR-024 | app.py | Test | Implemented |
| FR-025 | app.py, templates/settings.html | Test | Implemented |
| FR-026 | templates/settings.html | Test | Implemented |
| FR-027 | config.yaml, providers.py, app.py, templates/settings.html | Test | Implemented |
| FR-028 | providers.py:ComfyUIHAProvider, app.py | Test | Implemented |
| FR-029 | providers.py:ComfyUIDirectProvider | Test | Implemented |
| FR-030 | providers.py:resolve_prompt_variables | Test | Implemented |
| FR-031 | app.py:generation_status, providers.py:GenerationTracker | Test | Implemented |
| FR-032 | app.py, templates/settings.html, tests/test_gallery_history.py | Test | Implemented |
| FR-033 | providers.py, app.py, templates/settings.html, tests/test_providers.py, tests/test_functional.py | Test | Implemented |
| FR-034 | app.py, run.sh, config.yaml, templates/settings.html, tests/test_functional.py | Test | Implemented |
| FR-035 | app.py, run.sh, config.yaml, templates/settings.html, tests/test_functional.py | Test | Implemented |
| FR-036 | templates/settings.html, tests/test_ui_visual.py, tests/test_docker_integration.py | Test | Implemented |
| FR-037 | config.yaml, run.sh, app.py, epf-eink-addon/README.md, tests/test_options_channel.py | Test | Implemented |
| NFR-001 | config.yaml, build.yaml, Dockerfile | Inspection | Implemented |
| NFR-002 | config.yaml | Inspection | Implemented |
| NFR-003 | Dockerfile | Test | Implemented |
| NFR-004 | app.py, run.sh | Test | Implemented |
| NFR-005 | run.sh | Inspection | Implemented |
| NFR-006 | cpy.pyx, run.sh | Test | Implemented |
| NFR-007 | cpy.pyx | Analysis | Implemented |
| NFR-008 | settings.html | Test | Implemented |
| NFR-009 | app.py | Inspection | Implemented |
| NFR-010 | settings.html | Inspection | Implemented |
| IFR-001 | app.py | Test | Implemented |
| IFR-002 | app.py | Test | Implemented |
| IFR-003 | config.yaml, app.py | Test | Implemented |
| IFR-004 | config.yaml | Inspection | Implemented |
| IFR-005 | config.yaml | Test | Implemented |
| SEC-001 | run.sh, app.py | Inspection | Implemented |
| SEC-002 | Dockerfile | Inspection | Implemented |
| SEC-003 | config.yaml, app.py | Test | Implemented |
| SEC-004 | app.py | Inspection | Implemented |
| PER-001 | cpy.pyx | Test | Implemented |
| PER-002 | run.sh | Test | Implemented |
| PER-003 | app.py | Test | Implemented |
| FR-038 | app.py, calibration.py, cpy.pyx, templates/settings.html, tests/test_calibration.py | Test | Implemented (2.9.0) |
| FR-039 | app.py, calibration.py, cpy.pyx, templates/settings.html, tests/test_calibration.py | Test | Implemented (2.10.0) |
| FR-040 | calibration.py, app.py, templates/settings.html, tests/test_calibration.py | Test | Implemented (2.11.0; 2.11.1 sRGB inverse; 2.11.2 brightness-extreme key + non-blocking glare + corner-modal image; 2.11.3 corner markers drawn + apply-to-all + glare-as-note) |
| FR-041 | run.sh, app.py, config.yaml, tests/test_options_channel.py, README.md | Test | Implemented (2.12.0) |
| FR-042 | firmware/, epf-eink-addon/app.py, epf-eink-addon/tests/test_frame_contract.py | Test | Implemented (2.13.0) |
| IFR-006 | calibration.py, app.py | Test | Implemented (2.11.0) |
| NFR-011 | calibration.py | Analysis | Implemented (2.10.0) |
| SEC-005 | calibration.py, app.py | Test | Implemented (2.9.0) |
| PER-004 | app.py, calibration.py, cpy.pyx | Test | Planned (2.9.0) |

---

## 5. Open Issues and Risks

| ID | Description | Severity | Mitigation |
|----|-------------|----------|------------|
| OI-001 | `cpy.so` binary is committed to the repository; it is architecture-specific and will not work on non-amd64 platforms without recompilation during Docker build. | Medium | The Dockerfile recompiles the Cython module during build, overriding the committed .so. The committed file should be in .gitignore. |
| OI-002 | No TLS/HTTPS enforcement for ESP32 communication; images are served over plain HTTP on the local network. | Low | Acceptable for isolated LAN deployments; document in security guidance. |
| OI-003 | ~~The `color_enhance` slider in settings.html is capped at 2.0 while the config.yaml schema allows up to 3.0.~~ | ~~Low~~ | ~~UI inconsistency; slider max should match schema.~~ | **RESOLVED (v1.0.4)**: Slider max updated to 3.0. |
| OI-004 | ~~The `contrast` slider in settings.html is capped at 2.0 while the config.yaml schema allows up to 2.0 (matches). The `color_enhance` schema allows 0-3 but the slider only goes to 2.0.~~ | ~~Low~~ | ~~Align slider range with schema.~~ | **RESOLVED (v1.0.4)**: Slider range aligned with schema. |
| OI-005 | ~~NTP sync runs in a daemon thread with no graceful shutdown mechanism on container stop.~~ | ~~Low~~ | ~~Acceptable for container lifecycle; OS handles cleanup.~~ | **RESOLVED (v1.0.4)**: Graceful shutdown via threading.Event implemented. |
| OI-006 | No rate limiting on the `/download` endpoint; an ESP32 could trigger repeated Immich API calls. | Medium | ESP32 firmware controls call frequency; document expected behavior. |

---

## 6. Approval

| Role | Name | Date | Signature |
|------|------|------|-----------|
| Project Lead | EPF Project | 2025-11-08 | - |
| Quality Assurance | - | - | - |

---

*Document generated from codebase analysis of repository state at commit 52 on main branch + v1.0.4 enhancements. All requirements reflect implemented functionality, not planned features.*
