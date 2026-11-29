# EPF E-Ink Add-on

E-Paper Photo Frame integration for Home Assistant with **multi-source support** (Immich, ComfyUI via HA, ComfyUI Direct).

## About

This add-on provides a Flask server that:
- Fetches images from **multiple sources**: Immich photo library, ComfyUI via Home Assistant, or ComfyUI Direct
- Processes and optimizes images for 6-color E-Ink displays (800x480)
- Serves images to ESP32-based E-Paper frames
- Manages display sleep/wake cycles
- Monitors battery levels
- Supports AI-generated images with dynamic prompt templates

## Installation

1. Add this repository to your Home Assistant add-on store
2. Install the "EPF E-Ink Add-on"
3. Configure the add-on with your credentials (see below)
4. Start the add-on

## Configuration

> **Two channels.** *How to connect* — the source selection, the credentials and endpoints, the
> built-in-workflow seeds and `log_level` — lives in the **add-on options** (the HA config page).
> *What to show how* — rotation, colour, dithering, display mode, image order, date stamp, frame
> orientation/flip, gallery limits, sleep window — lives **only on the settings page** (runtime YAML,
> hot-reload, no restart). Since 2.8.0 the display settings are no longer add-on options; a value
> still present in the options file from an older version only seeds the first start. The secrets
> (`immich_api_key`, `ha_api_token`) are read from the options only and are never written to the
> runtime file; the settings page shows them as read-only status. Each card on the page is labelled
> with the channel it belongs to (`runtime YAML` or `HA option`).
>
> **Saving:** a field the page does **not** send keeps its stored value (that is why the date stamp is
> a select, not a checkbox — it must always send something). A field you **empty** does send, and so
> genuinely clears the stored value — the page names those fields and asks first. A workflow slot with
> JSON in it is refused if you give it **no name**, because the list is keyed by name.

### Image Source Selection

**image_source** (required)
- Select the source for images
- Options: `immich`, `comfyui_ha`, `comfyui_direct`
- Default: `immich`

### Immich Settings (image_source: immich)

**immich_api_key** (required)
- Your Immich API key
- Generate this in Immich under User Settings → API Keys

**immich_url** (required)
- URL to your Immich instance
- Example: `http://192.168.1.100:2283` or `https://immich.example.com`

**album_name** (required)
- Name of the Immich album to use for the frame
- Default: `eink`

### ComfyUI via Home Assistant (image_source: comfyui_ha)

> **Shared settings:** prompt, negative prompt, width/height, seed and the daily maximum apply to
> **both** ComfyUI sources. The settings page renders them once, in the **ComfyUI — Common Settings**
> card (since 2.4.1); the options below are the seed/fallback read at first start.

**ha_url** (required)
- URL to your Home Assistant instance
- Example: `http://192.168.1.100:8123`

**ha_api_token** (required)
- Home Assistant Long-Lived Access Token
- Create in HA: Profile → Long-Lived Access Tokens → Create Token

**comfyui_prompt**
- Prompt template for AI image generation
- Supports dynamic variables:
  - `{time_of_day}` → Context-aware (morning, afternoon, evening, night)
  - `{weather}` → Random (sunny, cloudy, misty, after rain, snowy)
  - `{season}` → Context-aware (spring, summer, autumn, winter)
  - `{day_of_week}` → Current day name
  - `{month}` → Current month name
  - `{random_element}` → Random element drawn from the `{time_of_day}` vocabulary
- Example: `A beautiful landscape at {time_of_day}, {weather} weather, {season} scenery, photorealistic`

**comfyui_negative_prompt**
- What to exclude from the generated image
- Example: `blurry, text, watermark, low quality`

**comfyui_width** / **comfyui_height**
- Output image dimensions
- Default: 800 x 480

**comfyui_seed**
- Random seed for generation
- `-1` = random (different image each time)
- Fixed number = reproducible results — but if nothing else in the graph changes either, every run is
  byte-identical and ComfyUI answers from its cache with the previous file (nothing new appears)
- Default: `-1`

**comfyui_max_generations**
- Maximum generations per day (protects GPU resources)
- Default: 50

**comfyui_entity_id** (optional)
- Target Home Assistant `ai_task` entity to generate into
- Leave empty to let the service pick its default entity
- Forwarded to the `ai_task.generate_image` service as its `entity_id` input
- Also editable on the settings page, which is the editing channel (runtime YAML, hot-reload); this
  option is the seed/fallback

### ComfyUI Direct - Expert Mode (image_source: comfyui_direct)

> **Shared settings:** prompt, negative prompt, width/height, seed and the daily maximum live in the
> **ComfyUI — Common Settings** card on the settings page — each of them exists exactly once there.

**comfyui_direct_url** (required)
- Direct URL to your ComfyUI server
- Example: `http://192.168.1.200:8188`

**comfyui_workflow_json** (optional)
- Custom ComfyUI workflow API JSON
- Leave empty to use default workflow
- The prompt, dimensions, and seed will be injected into the workflow

**comfyui_checkpoint** (optional)
- Model checkpoint for the built-in workflow
- Leave empty to **auto-detect**: the first checkpoint the server reports on
  `/object_info/CheckpointLoaderSimple` is used (queried once per run, never for a
  custom workflow JSON)
- Also editable on the settings page; ignored when `comfyui_workflow_json` is set

**comfyui_workflows** / **comfyui_active_workflow** (optional)
- Seed values for the named-workflow list: the option carries a JSON array, and the settings page
  is what you edit afterwards (hot-reload, no restart)
- Like every other settings-page value, they only seed the **first start** — after the first save
  on the settings page, the runtime file wins

### Named Workflows (settings page)

The settings page can hold several ComfyUI workflows and pick one in the **Active Workflow**
dropdown: the built-in workflow, or any named slot. Slots 1-4 take:

| Field | Meaning |
|-------|---------|
| Name | How the dropdown labels it; unique. A slot with JSON in it needs one — saving refuses it otherwise (an empty slot is simply left empty) |
| API JSON | The graph in ComfyUI **API format** — in ComfyUI use **"Save (Export)"**; the format ComfyUI stores by default (a UI graph) is rejected when you save, with a hint |
| Prompt / Negative prompt override | Text for this workflow; empty uses the global prompt fields above. Variables like `{time_of_day}` still work |
| Node mapping | For graphs whose text node is not a plain `CLIPTextEncode` node — Qwen-Image, for example, keeps the prompt in a custom node's `prompt` input: node id + input name to write to |
| Steps / CFG / Sampler / Scheduler | Sampling for this workflow; empty keeps the values inside the graph |

Dimensions and seed come from the shared **ComfyUI — Common Settings** card and are injected as
before (a node the add-on cannot reach — one whose value arrives through a link — keeps its own).
Selecting a workflow and saving applies **immediately**
(no add-on restart). If the selected name has no slot any more, generation falls back to the
built-in workflow and says so in the log.

### Display Settings (settings page only)

> These are **not** add-on options (since 2.8.0): the settings page — runtime YAML, hot-reload,
> no restart — is their single editing channel. A value still present in the options file from an
> older version only seeds the first start. The **Frame & Rotation** card holds orientation, flip
> and rotation; the **Image Enhancement** card holds colour, contrast and dithering.

**frame_orientation**
- How the physical frame is hung: `landscape` (the hardware-native orientation of the 800×480 panel) or `portrait` (hung on its side)
- Default: `landscape`
- A **global** setting owned by the settings page (seeded from the add-on option on first start). The pipeline auto-rotates a source image 90° only when its orientation does not match the frame orientation and it is not square; the web previews follow the wall orientation.

**frame_flipped**
- `true` when the panel was installed rotated 180° (upside down): pre-rotates the **frame picture alone** by 180° so it reads upright on the wall, while the dashboard previews keep their normal orientation — so the dashboard and the physical frame show the same orientation
- Options: `true`, `false`
- Default: `false`

**rotation_angle**
- Extra manual rotation in degrees, applied on top of the automatic orientation handling (90° steps, counter-clockwise)
- Options: 0, 90, 180, 270
- Default: 0 (keep it at 0 unless a picture needs manual fine-tuning)

**color_enhance**
- Color enhancement factor
- Range: 0.0 - 3.0
- Default: 1.8

**contrast**
- Contrast adjustment
- Range: 0.0 - 2.0
- Default: 0.9

**dithering_strength**
- Dithering intensity
- Range: 0.0 - 1.0
- Default: 1.0

**display_mode**
- How images fit the display
- Options: `fit` (letterbox), `fill` (crop)
- Default: `fill`

**image_order**
- Order for Immich image selection
- Options: `random`, `newest`
- Default: `random`

**dithering_method**
- Dithering algorithm
- Options: `atkinson`, `floyd-steinberg`
- Default: `atkinson`

**date_overlay**
- Draw the photo's EXIF date (`YYYY-MM-DD`) on the processed image, bottom-right corner
- Options: `true`, `false` — edited on the settings page, where it applies without a restart
- Default: `true`
- A **global** setting: it belongs to no source and applies to Immich, ComfyUI-via-HA and
  ComfyUI-direct alike. It only decides whether the pipeline may draw a date — a photo without an
  EXIF date (ComfyUI generations, RAW files converted by `rawpy`) shows none either way.

### Colour Calibration (settings page only)

An optional, per-panel **colour calibration** replaces the built-in, hand-tuned 6-colour reference
with one **measured from your own panel**. It is **off by default** and changes nothing until you
measure and enable it — the firmware and the frame's wire format are untouched (only the per-pixel
dithering thresholds move).

- **How:** on the settings page open the **Panel Colour Calibration** card and click *Show card on
  the frame*. Photograph the card that appears (3–8 photos, any orientation), then *Upload & measure*
  and *Apply*. The card is located **geometrically in your photo** (auto-detect, or by **marking its
  four corners** if it is in a frame / behind glass), so a framed or angled shot measures correctly;
  each photo shows whether it read OK or needs attention (too bright/dim, glare, …). The result is
  stored in a per-panel `calibration.json` and hot-reloads.
- **Enable:** the “Use measured palette” switch turns the measured palette on for every image
  source.
- **Corrected rendering (Phase 2, optional):** in the *Dithering Method* list pick **Calibrated
  Atkinson** or **Calibrated Floyd-Steinberg** to additionally apply a per-panel **colour-correction
  table** (compensating for your panel’s dot gain and ink response). Four sliders — **Strength,
  Chroma, Warmth, Tint** — fine-tune the correction (defaults are neutral). A calibrated method with
  no measurement, or Strength 0, simply falls back to the plain measured-palette path.
- **Revert:** *Reset* deletes the calibration and restores the built-in reference.

### Your Settings & Calibration (data location, backup, surviving updates)

Everything you change is stored in the **add-on's data folder** (not in the container image), so it
survives an add-on **update and reinstall**:

| File | What it holds |
|------|---------------|
| `config/config.yaml` | every display setting (source, rotation, frame orientation, sleep window, gallery cap, calibration switch, …) |
| `config/calibration.json` | the measured panel palette + dot-gain (FR-038) |
| `photos/` | previews, `latest.bmp`, `tracking.txt`, the gallery shots |

- **Where it lives:** in Home Assistant the supervisor bind-mounts the add-on's data folder, and the
  add-on **auto-detects** it (see the *Data dir* line in the add-on's **Startup log**). In a bare
  Docker container it falls back to the working dir. To pin the path explicitly (e.g. on a
  supervised install where the mount is elsewhere), set the **`data_dir`** add-on option in
  *Configure* — it takes priority over auto-detection.
- **Back it up before a reinstall:** open the settings page → the *Download settings* button fetches a
  `.tar.gz` of `config.yaml` + `calibration.json` (so a reinstall never loses your settings/calibration).
  The on-disk host path is `…/addon_configs/epf-eink-addon/` (HAOS) or `…/addons/epf-eink-addon/`
  (supervised).

### Gallery (settings page only)

**gallery_max_count**
- Maximum number of shots the Gallery keeps. The unit is the **shot** (its `original` + `processed`
  pair): pruning drops whole shots, so a shot is never left as half a pair
- Range: 1 - 500
- Default: 50

**gallery_retention_days**
- How long archived shots are kept; a shot older than this is deleted — whole — on the next cleanup
- Range: 1 - 365
- Default: 7

The Gallery lists **shots**, not files: one entry is the `original` + `processed` pair of one
generation, sorted by the newest file of that pair, and both limits above are counted in **shots** —
so a pruned generation disappears complete and the number you set is the number of cards you see.
The live slot (the `latest_*` files behind the "current photo" cards) is a single slot, is counted
per file, and is never touched by gallery pruning.

Clicking a thumbnail — in the Gallery or on the Dashboard — zooms the image into a lightbox overlay
rather than opening a new browser tab: it animates out of the thumbnail you clicked, `←`/`→` step
through the shots, and `Esc` (or a click beside the image) closes it again.

### Power Management (settings page only)

**wakeup_interval**
- Time in minutes between image updates
- Range: 30 - 1440 (30 minutes to 24 hours)
- Default: 1440 (24 hours)

**sleep_start_hour** / **sleep_start_minute**
- Start of sleep window (display off)
- Default: 23:00

**sleep_end_hour** / **sleep_end_minute**
- End of sleep window (display on)
- Default: 06:00

### Logging

**log_level**
- gunicorn log verbosity
- Options: `debug`, `info`, `warning`, `error`
- Default: `info`

## API Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/` | GET/POST | Settings web interface |
| `/health` | GET/HEAD | Health check (source-agnostic) |
| `/download` | GET | Serve image to ESP32 (hex format) |
| `/prepare-photo` | POST | Manually prepare next photo |
| `/preview-original` | GET | Preview original source image |
| `/preview-processed` | GET | Preview processed E-Ink image |
| `/preview-delivered` | GET | Preview last delivered image |
| `/preview-status` | GET | Get preview status info |
| `/api/battery-status` | GET | Get battery voltage/percentage |
| `/api/generation-status` | GET | Get ComfyUI generation tracking info |
| `/sleep` | GET | Get ESP32 sleep duration |
| `/cleanup-previews` | POST | Clean up old preview files |
| `/preview-photo` | GET | Serve a preview image (processed, falling back to original) |
| `/api/gallery-previews` | GET | List the archived shots (one entry per generation: original + processed) |
| `/preview-file/<filename>` | GET | Serve a specific preview file |

## Usage

1. Configure your ESP32 to point to: `http://homeassistant.local:5000`
2. The ESP32 will fetch a new image at each wake cycle
3. View logs in the Home Assistant add-on interface
4. Use the web settings interface to switch between image sources

## Hardware Requirements

- ESP32 (FireBeetle ESP32-E recommended)
- 7.3" E-Ink display (Waveshare 7.3inch e-Paper, 6-color)
- LiPo battery (optional, for battery operation)

## Architecture

The add-on uses a **Provider Architecture** pattern:
- **ImageProvider** (abstract base class) defines the interface for all image sources
- **ImmichProvider** fetches from Immich photo server
- **ComfyUIHAProvider** generates via Home Assistant `ai_task.generate_image` service
- **ComfyUIDirectProvider** connects directly to ComfyUI API (expert mode)
- **Provider Factory** creates the appropriate provider based on `image_source` config

This design allows adding new image sources without modifying the core application logic.

## Building & Releasing

- `docker build -f epf-eink-addon/Dockerfile -t epf-eink:local epf-eink-addon` produces a runnable
  image; the per-architecture base images are listed in `epf-eink-addon/build.yaml` (used by
  Home Assistant when building the add-on from this repository).
- The settings-page **footer is self-describing**: the version comes from the add-on manifest's
  `version:` field (`epf-eink-addon/config.yaml`), the build date is stamped by the `Dockerfile`
  at image-build time. Neither needs to be — or may be — maintained by hand in `app.py`.
- **To release:** bump `version:` in `epf-eink-addon/config.yaml`, commit and push (tag
  `v<version>`). Home Assistant rebuilds the add-on image whenever the version changes.
- **Optional build flags:** `--build-arg ADDON_VERSION=<ver>` overrides the manifest version in
  the footer; `--build-arg SOURCE_DATE_EPOCH=<epoch>` pins the build date for reproducible images.

## Support

For issues, questions, or contributions:
- [GitHub Issues](https://github.com/Zippo2000/epf-homeassistant-addons/issues)
- [Original EPF Project](https://github.com/jwchen119/EPF)

## Credits

Based on the EPF project by jwchen119.
