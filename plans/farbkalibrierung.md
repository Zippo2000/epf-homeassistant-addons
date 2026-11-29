# Farbkalibrierung des Panels (v2.10.0)

**Ziel:** Die sechs Panel-Farben **pro Panel messen** statt sie zu raten: Der Nutzer
fotografiert eine 3×3-Kalibrierkarte, die der Frame einmal über `/download` zeigt, und das
Add-on leitet daraus (a) die **gemessene Palette** (6 RGB) und (b) einen **dot_gain** ab.
Beides treibt ab dann die **Dither-Entscheidung** serverseitig – **Firmware und Wire-Format
(`frame.txt`, 6 Indizes) bleiben 100 % unverändert.** Die heutige Implementierung (tuned
`epd_colors`, Floyd/Atkinson) bleibt der **Standardweg und funktioniert weiter zu 100 %**;
Kalibrierung ist eine **zusätzliche, opt-in** Schicht.

**Status:** **Beide Phasen sind geliefert und getestet.** **Phase 1 (gemessene Palette + Karte + Routen, FR-038) = v2.9.0** (2026-11-28). **Phase 2 (FR-039: Korrekturtabelle + `dot_gain`-Kantenmodell + `calibrated_*`-Modi) = v2.10.0** (2026-11-28, `tests/test_calibration.py`, jetzt 32 Fälle grün; L0 **381 passed / 12 skipped**). Die Korrekturnorm wird per **NumPy-only Gauss-Newton** (17³-Grid) gebaut, **LRU-gecacht (≤ 4)**, der heiße Render fügt nur **einen vektorisierten LUT-Pass** (~0,08 s für 800×480) hinzu – **kein neues Cython, keine Firmware-/Wire-Änderung**, alle 5 Build-Architekturen bleiben unterstützt. Die
ASPICE-Deliverables sind angelegt: **FR-038/FR-039** (+ IFR-006, NFR-011, SEC-005, PER-004) in
EPF-REQ-001 und **TC-FR-038/039, TC-IFR-006, TC-NFR-011, TC-SEC-005, TC-PER-004** in EPF-TST-001
(Phase 1 *und* Phase 2 *Executed/Passed*). **Quellmaterial:** Upstream
`jwchen119/EPF` (`epf/calibration.py`, `epf/dither.py`, `epf/imaging.py`) – dort in Numba,
hier per **Pfad 2 (NumPy-only, `cpy.pyx` bleibt der heiße Ditherer)** portiert.

**Quell-Bezug:** `epf/calibration.py` (Speicher + Messung), `epf/dither.py`
(`_classic`/`_panel_mean`/`_build_classic_table`/`_trilinear`/`_lab`/`_to_linear`/
`_smooth_table`), `epf/imaging.py` (`CALIBRATED_PALETTE`, `CARD_LAYOUT`, `calibration_card`,
`PHOTO_FORMATS`, `EPD_W/H`).

---

## 0 · Entscheidungen aus der Analyse (die offenen Punkte)

| Punkt | Entscheidung |
|---|---|
| **7.1** additive Option | Ja. `calibration.on=false` ist der Standardweg; `convert_*`/`convert_to_hex_format` behalten ihre heutigen hartkodierten/tuned Werte als **Default**. Kalibrierung tauscht nur die **Referenz-Palette** + (Phase 2) eine **Input-Korrektur** aus. |
| **7.2** Tabelle-Bau-Auslöser | Beim **Apply** (Kalibrierung speichern) einmal vor-bauen, nicht lazy am ersten Frame → kein verzögerter Wake. LRU-Cache (max 4 Tabellen). |
| **7.3** Tabellen-Bau | **NumPy-Port der Gauss-Newton-Inversion** (keine Numba). Forward- und Final-Dither sind **derselbe** `cpy` → intern konsistent, unabhängig von Upstreams Rounding. Der Rest (`_panel_mean`, `_trilinear`, `_lab`, `_smooth_table`) ist Upstream **schon** reines NumPy → 1:1. Hinweis: unser `cpy` trunciert die *Summe*, Upstream `_classic` den *Fehlerterm* vor dem Add → minimale (irrelevante) Rounding-Differenz; wir sind intern exakt, weil beides `cpy` ist. |
| **7.4** Kalibrierung mit Atkinson? | **Ja.** Die **gemessene Palette** ist algorithmusunabhängig (nur Palette-Referenz-Tausch) → geht mit **Floyd UND Atkinson** (Phase 1). Die **Korrekturtabelle** (Phase 2) braucht einen *Matching*-Vorwärts-Dither; Atkinson bekommt **eigene** Tabelle (gleicher Aufbau, eigener LRU-Eintrag). Da unser **Default = Atkinson** ist, ist das nicht optional, sondern zentral. |
| **7.5** `strength`-Default | Bewusst setzen (nicht blind von Upstream übernehmen). Phase 1: `dithering_strength`-Default bleibt, wie heute. Phase 2: `strength=1.0` (volle Korrektur) als Default für die kalibrierten Modi; `0` ≈ reiner Dither ohne Korrektur. |

**Kurzantwort 7.4:** Kalibrierung = (1) **gemessene Palette** (algorithmusfrei, beides) +
(2) **Korrekturtabelle + dot_gain** (algorithmusspezifisch, aber für Atkinson baubar). Phase 1
liefert (1) und macht die Kalibrierung schon mit dem Atkinson-Default nutzbar.

---

## 1.1 · Verifikation (2026-11-28, gegen echten Code)

Beim Plan-Durchgang wurden zwei Annahmen korrigiert:

1. **Wire-Index-Raum ist 7-Slot, nicht „0–5 straight“.** Unser Repack (`app.py:511` `depalette_image`)
   macht `indices[indices > 3] += 1` → die Firmware-Color-Codes sind **{0,1,2,3,5,6}**, **Slot 4
   ungenutzt** (7-Slot-Raum, 6 genutzt – die EPD-Farbcode-Tabelle der Firmware). **Konsequenz:** jede
   *neue* Packung muss dieses Remap beibehalten (oder `depalette_image` weiterverwenden); „direkte
   0–5-Index-Packung“ würde Blau/Grün um einen Slot verschieben und die Farbcodierung brechen. Die
   gemessene Palette hält dieselbe 6er-Reihenfolge (`NAMES`: black,white,yellow,red,blue,green) →
   Position-Remap bleibt identisch, also Farbcodierung unverändert.
2. **Dithering passiert im Prepare-Pfad, nicht in `/download`.** Beide `/download`-Pfade laden
   `latest.bmp` und repacken (`app.py:1241/1282`). Dither-Änderung (Ph. 1/2) sitzt in
   `scale_img_in_memory` (→ `latest.bmp`). Die **Karte** ist ein **Early-Return** ganz oben in
   `/download` (nach `batteryCap`, vor der `latest.bmp`-Prüfung) → baut ein Karten-BMP, repackt, setzt
   das Flag zurück.

Abgeleitete Korrekturen im Folgenden: „byte-identisch“ → „gleicher Algorithmus / intern konsistent“;
Tabellen-Bau-Dauer ~5–15 s; `convert_indices` nur für den kalten Vorwärtsgang.

---

## 1 · Was Kalibrierung technisch bewirkt (und was sie *nicht*)

Zwei **getrennte** Effekte – wichtig für das Phasing:

| Effekt | Wobei | Aufwand | Algorithmus |
|---|---|---|---|
| **(1) Gemessene Palette als Dither-Referenz** | Dither vergleicht den Pixel gegen die *tatsächlich gemessenen* 6 Farben statt gegen PURE/tuned → richtige Index-Entscheidung für das, was das Panel **wirklich** zeigt | klein (Parameter-Tausch) | **Floyd + Atkinson** |
| **(2) Korrekturtabelle + dot_gain** | Per-Pixel-**Input-Prekorrektur** (Hue/Chroma-LUT) + Kantenmodell (weiß↔Farb-Dot leckt `dot_gain`-Anteil) → z. B. Haut nicht gelb | groß (Tabellen-Bau, ~5–15 s kalt, cached) | Floyd **oder** Atkinson (jeweils eigene Tabelle) |

- **Firmware/Wire: keine Änderung.** Die **Firmware-Color-Codes** bleiben {0,1,2,3,5,6} (Slot 4
  ungenutzt, s. §1.1); nur die **Entscheidungsgrenzen** (welcher Code pro Pixel) verschieben sich.
  `frame.txt`-Format, Remap und Packung identisch.
- **Upstream-Konstanten** (Referenz beim Port): `CLIPPED=0.97`, `DARK=0.03`, `GLARE=0.12`,
  `UNRECOGNISED=25.0`, `OUTLIER=8.0`, `DOT_GAIN_RANGE=(0.03,0.25)`, `CC_GRID=17`, `CC_STAY=0.01`.

---

## 2 · Ist-Stand (unsere Pipeline, mit Belegen)

| Baustein | Beleg |
|---|---|
| 6-Farben-Palette (tuned, = statische Referenz für **ein** Panel) | `app.py:338` `palette` |
| Ditherer (Cython, **hartkodierte** `epd_colors`, farbiges RGB-Output) | `cpy.pyx:95` `convert_image`, `cpy.pyx:175` `convert_image_atkinson`; Wrapper `app.py:115-139` |
| Skalierung + Enhance + Dither-Entscheidung | `app.py:572` `scale_img_in_memory` (Dither 608–619) |
| Repack: `depalette_image` → Hex → `frame.txt` | `app.py:507` `depalette_image`, `app.py:514` `convert_to_hex_format` |
| `dithering_method` (Default **atkinson**) | `app.py:189`/`app.py:243` |
| `/download` (Frame-Poll, `frame.txt`) | `app.py:1216` |
| Globale, source-unabhängige Einstellung (Vorbild) | `date_overlay` (top-level Runtime-YAML) |
| Config-Kanäle (19 Optionen / 17 Runtime-YAML, seit 2.8.0) | `AGENTS.md` §Configuration |

**Kernaussage:** Unsere `palette`/`epd_colors` sind bereits eine *manuelle* Kalibrierung für ein
Referenz-Panel. Das hier ersetzt sie durch eine **gemessene, pro-Panel** – und (Phase 2) ergänzt
die Input-Korrektur + Kantenmodell.

---

## 3 · Architektur des Port (Pfad 2)

Prinzip: **Numba wird durch unseren Cython-Floyd ersetzt** (Upstream ist in `dither.py` nur `_classic`
`@njit`, laut Doku byte-identisch zu `cpy.convert_image`; der Rest ist reines NumPy; s. §1.1 zur Rounding-Differenz).

```
[Standardweg, calibration.on=false — UNVERÄNDERT]
load_scaled → Color/Contrast → cpy.convert_image/atkinson (tuned epd_colors) → depalette(tuned) → frame.txt

[Phase 1, calibration.on=true — gemessene Palette, Floyd ODER Atkinson]
load_scaled → Color/Contrast → cpy.convert_*(measured palette)  → depalette(measured) → frame.txt

[Phase 2, calibration.on=true + Korrektur — Floyd ODER Atkinson]
load_scaled → Color/Contrast
   → corrected = img + strength·(trilinear(table, img) − img)      # 1 vektorisierter NumPy-LUT
   → cpy.convert_*(corrected, palette, strength)  → farbiges RGB (wie heute)
  → **bestehender** Repack: depalette_image(pixels, active_palette) [+ Remap] → frame.txt
   (table = pro (method, strength, palette, dot_gain, chroma, warmth, tint) gebaut, LRU, beim Apply)
```

**`convert_indices` (Index-Array) wird NUR für den *kalten* Tabellen-Vorwärtsgang** gebraucht
(`_panel_mean` braucht Indizes). Der *heiße* finale Render bleibt **farbiges Output + bestehendes
Remap-`depalette_image`** – so bleibt die Farbcodierung exakt wie heute (s. §1.1, Korrektur 1/5).

Keine neuen Dependencies (nur `numpy`, `Pillow`+`ImageCms`, `pillow-heif`, `rawpy` – alle da).
Alle 5 Archs bleiben lauffähig (kein Numba/llvmlite → 32-bit ARM/i386 okay).

---

## 4 · Phase 1 — gemessene Palette (beide Algorithmen)  ← **Kern, beantwortet 7.4**

Kleiner, voll nutzbarer Schritt: Kalibrierung tauscht die Dither-Referenz auf die **gemessenen**
6 Farben. Funktioniert mit **Floyd und Atkinson**.

**cpy.pyx (additiv, 100 % rückwärtskompatibel):**
- `convert_image` und `convert_image_atkinson` bekommen einen **`palette`-Parameter mit Default =
  heutigen tuned `epd_colors`**. Bestehende Aufrufe `convert_image(img, strength)` ändern sich
  **nicht** → Byte-identisches Legacy-Verhalten (7.1).
- (Optional, für Phase 2) zusätzlich `convert_indices(image, palette, strength)` und
  `convert_indices_atkinson(...)` → liefern das **uint8-Index-Array** (0..5) statt farbigem RGB –
  **nur für den *kalten* Tabellen-Vorwärtsgang** (`_panel_mean` braucht Indizes). Der heiße finale
  Render bleibt farbiges Output + bestehendes Remap-Repack (s. §1.1).

**app.py:**
- Neues Modul-/Konfig-Paar: `active_palette` (gemessen wenn `calibration.on`, sonst tuned) und
  `active_dot_gain`. Wird in `scale_img_in_memory` an den Ditherer und an
  `depalette_image`/`convert_to_hex_format` übergeben (Repack mit derselben Palette).
- Runtime-YAML (global, wie `date_overlay`): `calibration.on` (bool), `calibration.palette`
  (6×RGB), `calibration.dot_gain`, `calibration.measured_at`, `calibration.photos_used`.
  Hot-Reload via Watchdog (baut neu, wenn `on`/Werte wechseln).
- **Kein** Add-on-Option (physikalisch pro-Panel, gehört in den Runtime-YAML-Kanal).

**Speicher** `calibration.json` (neben `config/config.yaml` in der git-ignored `config/`-Bind-Mount):
- `defaults()` = Upstream `CALIBRATED_PALETTE` (Referenz-Panel) + `dot_gain`-Default.
- `current()` (lesen/validieren), `save()`, `reset()` (Datei löschen), `version()`
  (Änderungsmarker → stale-Prepare erkennen).
- **Fotos werden nirgends gespeichert** (nur Bytes → Messung).

**Karte + Messung (Routen, alle `_no_store`):**
- `POST /calibration/card` → setzt `calibration_pending=True`.
- `GET /download`: **Karten-Zweig** – wenn `pending`: einmal die **3×3-Karte** (6 Farben + 3
  Schachbretter, `imaging.calibration_card()` → `convert_to_hex_format`) als Hex zurückgeben,
  dann Flag löschen (nächster Wake wieder normal). **Frame rendert das Hex – keine Firmware-Änderung.**
- `POST /calibration/measure` (Feld `photo` ×N + `corners` als JSON-Liste, 4 Ecken pro Foto als
  Breiten-/Höhen-Bruch, in **beliebiger** Reihenfolge) → `measure()`.
- `GET /calibration` (Status), `POST /calibration/apply` (letzte Messung speichern → `save()`),
  `POST /calibration/reset`.

**`active_palette`-Selektion (7.1):** Der getunten `palette` (Global, `app.py:338`) bleibt **Default**
und wird **nicht in-place umgeschrieben**. Eine neue Variable `active_palette` wählt *zur Aufrufzeit*
(gemessen wenn `calibration.on`, sonst tuned) und wird an Dither **und** `depalette_image` übergeben –
damit beide dieselbe 6er-Reihenfolge/-Position sehen. `on=false` ⇒ exakt heutiges, byte-identisches
Verhalten.

**`calibration.py`-Port (reines NumPy/Pillow, 1:1):**
`open_photo` (ICC→sRGB→**linear**→Downscale, **gebandet** gegen ~580 MB bei 48 MP) ·
`_homography`/`_around` (4 Ecken, 8 Platzierungen) · `_cells` (Zellen-Mediane + Spread) ·
`_dot_gain` (aus Schwarz/Weiß- und Rot/Weiß-Schachbrettern) · `_read_photo` (Validierung:
`unrecognised`/`overexposed`/`too_dark`/`glare`/`unexpected`) · `measure` (mehrere Fotos per
**Median** zusammenfassen, **Ausreißer** ab `OUTLIER` aussortieren).

**`imaging`-Zusätze (1:1):** `CALIBRATED_PALETTE`, `CARD_LAYOUT`
(`(('black','white','yellow'),('red','blue','green'),(('black','white'),('red','white'),
('yellow','blue')))`), `calibration_card()` (800×480-RGB-Grid), `PHOTO_FORMATS`
(`JPEG/PNG/WEBP/HEIF`), `EPD_W=800`/`EPD_H=480`.

→ **Nach Phase 1:** Nutzer misst sein Panel; Floyd *und* Atkinson dithern danach gegen die
gemessene Palette. dot_gain wird gemessen + gespeichert (wird in Phase 2 wirksam).

---

## 5 · Phase 2 — Korrekturtabelle + dot_gain (classic_cc)  ← **optionaler zweiter Schritt**

Der Upstream-„Druckertreiber“-Effekt: ein per-Pixel-LUT, das das Eingangsremapping so wählt, dass
auf dem Panel **Hue/Chroma** stimmen (nicht nur Lightness), plus das **Kantenmodell** (dot_gain).

**Neue Dither-Modi (additiv):** `calibrated_floyd` / `calibrated_atkinson` (bzw. Toggle
„Korrektur an/aus“ auf dem gewählten Basismodus).

**Tabellen-Bau (NumPy-Port, 7.3; kalt, ~5–15 s, **LRU** max 4, Key =
`(method, strength, palette-tuple, dot_gain, chroma, warmth, tint)`; beim **Apply** gebaut, 7.2):**
1. **Vorwärts:** 17³=4913 Grid-Farben → 40×40-Patch → `cpy.convert_indices[_atkinson](patch, PURE, strength)`
   → `_panel_mean(idx, measured_palette_lin, dot_gain, crop)` → CIELAB `shown`.
   (chunked ~60 MB, `CC_CHUNK=256`).
2. **Ziel `want`:** `shown`-Lightness + Hue/Chroma (gemessen am Grau, das der Dither bei dieser
   Lightness zeigt) + `chroma`/`warmth`/`tint`-Adjustments.
3. **Inversion:** gedämpfte **Gauss-Newton** (40 Iter., `CC_STAY=0.01`) → Eingangsremapping.
4. **`_smooth_table`** (Gauß-Weichung, `sigma=0.7`).

**Tabellen-Bau (kalt, ~5–15 s, einmal, LRU; beim Apply – 7.2):** 4913 `cpy.convert_indices`-Calls
auf 40×40-Patches + NumPy-`_panel_mean` (chunked ~60 MB) + Gauss-Newton + `_smooth_table`. Vorwärts-
Dither = **derselbe Algorithmus wie der finale** (Floyd-Tabelle → Floyd-Final; Atkinson-Tabelle →
Atkinson-Final) → intern konsistent.

**Render (heiß):** `corrected = img + strength·(trilinear(table, img) − img)` (ein vektorisierter
NumPy-Call) → `cpy.convert_*` (farbiges Output gegen `active_palette`) → **bestehendes**
`convert_to_hex_format`/`depalette_image` (Remap {0,1,2,3,5,6}) → `frame.txt`. **Keine neue Packung**
→ Farbcodierung wie heute (s. §1.1, Punkt 1).

**Atkinson-Tabelle (7.4):** gleicher Aufbau, Vorwärts-Dither = Atkinson → **eigener** LRU-Eintrag.
Kann separat aktiviert/gated werden; ohne Atkinson-Tabelle gilt für Atkinson nur Phase 1.

**dot_gain-Kantenmodell** (in `_panel_mean`): gemessener `dot_gain` (Phase 1) fließt hier ein.
**Reduzierter Erst-Port:** `dot_gain=0` beim Bau → nur Palette-Korrektur; dot_gain später dazu.

---

## 6 · UI (`templates/settings.html`)

- Neue **Kalibrierungs-Karte** (globaler Bereich, wie `date_overlay`):
  - Status (gemessen / Default, `measured_at`, `photos_used`, `dot_gain`).
  - Button **„Karte auf Frame anzeigen“** (→ `POST /calibration/card`; Hinweis: Frame wacht kurz auf).
  - **Foto-Upload** + **4 Ecken markieren** (Canvas-Overlay, beliebige Reihenfolge) →
    `POST /calibration/measure` → Ergebnis-Preview (Pro-Photo-Report, Palette-Vorschau).
  - **Apply** / **Reset**; Hinweis „wirkt nach Speichern, Frame wird neu vorbereitet“.
- Dither-Selektor: heutige Werte (`floyd-steinberg`, `atkinson`) bleiben; optional
  `calibrated_floyd`/`calibrated_atkinson` (Phase 2).
- **CSP**, `POLL_INTERVALS`/`NOTIFICATION_DURATION`-Konstanten und Lightbox-Struktur bleiben
  unangetastet; neue Felder **einmalig** pro Config-Key (2.4.1-Regel); Overlay-Markup außerhalb
  `#settingsForm`.

---

## 7 · Config-Kanäle & Version

- Kalibrierung = **globale, source-unabhängige** Runtime-YAML-Einstellung (hot-reload).
- **Kein** neues Add-on-Option → die 19 Optionen von 2.8.0 bleiben unverändert.
- **Version:** Minor-Bump **2.8.0 → 2.9.0** in `config.yaml` **im selben Commit** wie die Feature;
  dazu `CHANGELOG.md`-Eintrag `[2.9.0]` + **Version-Roll-forward** aller versionspinnenden Doks
  (`TESTSPEC.md`/`ANALYSE.md` „Stand v…“, `AGENTS.md` Fallzahlen, `docs/test_report_aspice.md`,
  wenn die Suite wächst) – gemäß AGENTS.md („Changelog + Doc-Roll-forward im selben Commit“).
- **FR-Katalog:** neue **FR** (z. B. FR-038 „Panel-Farbkalibrierung“, ggf. FR-039 „Korrektur-
  Modus“) + passende TC in `docs/requirements_*`/`test_*`; neue Testdatei `tests/test_calibration.py`.

---

## 8 · Tests (L0 offline; L1/L3 unverändert)

**`tests/test_calibration.py` (offline, `tmp_path`, synthetische Karten):**
- **Speicher-Roundtrip:** `save()`→`current()`; `reset()`; malformierter JSON → `defaults()`.
- **`measure()` auf synthetischer Karte:** perfekte Karte → Palette ≈ bekannte Werte, `usable=true`;
  2. Foto mit Abweichung → Ausreißer-Aussortierung; `dot_gain` innerhalb `DOT_GAIN_RANGE`.
- **Karten-Render:** `calibration_card()` hat 800×480, 9 Zellen, Schachbretter.
- **`/download`-Karten-Zweig:** `pending` → liefert Karte **einmal** (Early-Return vor der
  `latest.bmp`-Prüfung), dann normal; `frame.txt`-Format korrekt.
- **Remap-Guard:** `depalette_image`-Output bleibt im 7-Slot-Raum {0,1,2,3,5,6} (Slot 4 ungenutzt);
  der neue Pfad verschiebt die Farbcodierung **nicht** (Regression-Test gegen 2.8.0-Byte).
- **`convert_*`-Parameter-Default:** `convert_image(img, strength)` ohne Palette-Arg = **byte-
  identisch** zu heute (7.1-Guard); mit gemessener Palette → andere Indizes.
- **`convert_indices`-Parität:** Index-Array ↔ Farbiges-Output konsistent (nur Vorwärts-Gang);
  **`active_palette`-Default-Guard:** `convert_image(img, strength)` ohne Palette-Arg = byte-identisch
  zu 2.8.0 (7.1).
- **Routen:** 400/409/200-Pfade (missing corners, zu viele Fotos, nothing_measured, write_failed).
- **(Phase 2)** **Tabellen-Determinismus:** gleicher Key → gleiche Tabelle (LRU); `strength=0` ≈
  unkorrigiert; LUT-Vektorisierung korrekt; Atkinson- und Floyd-Tabelle unterscheiden sich.
- **Additiv-Guard (übergeordnet):** mit `calibration.on=false` ist das **gesamte** Output-Byte
  identisch zum 2.8.0-Verhalten.

**L1 (live):** Wire-Vertrag `/download` (`frame.txt`) bleibt → keine neuen Live-Kriterien; die
Karten-Anzeige ist ein einmaliger, manuell getriggertes Feld-Test (L4). **L3:** Produktion-Image
smoke bleibt grün (`/health`, `/download`).

---

## 9 · Risiken & bewusste Abweichungen

| Risiko | Mitigation |
|---|---|
| **Default-Look ohne eigene Messung** ≠ Upstream-Referenzpalette (z. B. unser Rot (191,0,0) vs. deren (166,73,69); deren „Schwarz“ (84,69,78) vs. unseres (0,0,0)) | `calibration.on=false` bleibt **Default** → kein Look-Change für Bestand; Upstream-Default nur Fallback, wenn man Kalibrierung aktiviert *ohne* Messung – im UI klar als „Default-Panel, bitte messen“ kennzeichnen. |
| `strength`-Semantik | Bewusst setzen (7.5); `0` als „aus“ dokumentieren. |
| **48-MP-Handyfoto** (~580 MB float32) | `open_photo` **gebandet** (Upstream-Ansatz) + Downscale; `CALIBRATION_MAX_PHOTOS`-Cap. |
| 5 Archs | **Kein Numba** → armhf/armv7/i386/aarch64/amd64 alle grün. |
| Atkinson-Korrektur nur in Phase 2 | Phase 1 macht Kalibrierung schon mit Atkinson-Default nutzbar (nur Palette). |

---

## 10 · Offene Punkte / Next

- **Phase-2-Go/No-Go:** Palette-nur (Phase 1) reicht schon für den Haupt-Nutzen; die
  Hue/Chroma-Korrektur + dot_gain ist der Extra-Wurf. Empfohlen: **Phase 1 shippen** (2.9.0),
  **Phase 2 als 2.9.x/3.0** folgen lassen.
- **Atkinson-Tabelle** (Phase 2): bauen (eigener LRU-Eintrag) oder Atkinson auf Phase 1 begrenzen.
- **Bau-Zeit am Apply** (~5–15 s, Phase 2): im Hintergrund/Prepare ausführen, UI-Fortschritt.
- **Karte auf einem 180°-gemounteten Panel** (2.6.9/2.6.10 `frame_flipped`): Messung ist
  rotationsinvariant (8 Platzierungen), sollte aber im Feld verifiziert werden.

---

## 11 · Quellreferenzen (Upstream `jwchen119/EPF`, Stand `v1.4.2` / 2026-11-08)

| Datei | Funktion / Konstante |
|---|---|
| `epf/calibration.py` | `defaults/current/version/save/reset`; `open_photo`; `_homography/_around/_cells/_dot_gain/_read_photo`; `measure`; `CLIPPED/DARK/GLARE/UNRECOGNISED/OUTLIER/DOT_GAIN_RANGE/BLOCKING`; `MAX_SIDE/CELL_CORE/SAMPLES` |
| `epf/dither.py` | `_classic` (`@njit`), `_panel_mean` (dot_gain-Modell), `_trilinear`, `_lab/_to_linear`, `_smooth_table`, `_classic_table/_build_classic_table` (Gauss-Newton), `CC_GRID=17/CC_STAY=0.01/CC_CHUNK=256`, `DOT_GAIN=0.13`, `CC_NEUTRAL/CC_TABLES_KEPT` |
| `epf/imaging.py` | `CALIBRATED_PALETTE` (Default), `CARD_LAYOUT`, `calibration_card()`, `PHOTO_FORMATS`, `EPD_W/H`, `palette` |
| `app.py` (Upstream) | `/calibration`, `/calibration/card`, `/calibration/measure`, `/calibration/apply`, `/calibration/reset`; `/download`-Karten-Zweig (`state.calibration['pending']`); `render_asset` (bei `classic_cc` → `measured`) |

> **Fork-Kontext:** Wir forkten von der *alten Single-File-Struktur* (vor Upstream-Commit
> `499b440`, 2026-08-15, der die `epf/`-Struktur + Numba einführte). Dieses Feature wird **nicht**
> als Upstream-Code-Kopie portiert, sondern als **Pfad-2-NumPy-Umsetzung** in unser bestehendes
> Single-File-Modell (`app.py` + `providers.py` + `cpy.pyx`) – Firmware & Wire bleiben unverändert.

---

## 12 · Requirements & Testfälle (ASPICE-Deliverables)

| Deliverable | ID | Status |
|---|---|---|
| FR | **FR-038** Panel Colour Calibration (Measured Palette) | Planned (2.9.0) |
| FR | **FR-039** Calibration Correction Mode (Table + dot_gain) | Planned (2.9.0, phase 2) |
| IFR | **IFR-006** Calibration Photo Formats (JPEG/PNG/WEBP/HEIF, 8 corner orders) | Planned (2.9.0) |
| NFR | **NFR-011** Correction-Table Build Memory (chunked, LRU ≤ 4) | Planned (2.9.0) |
| SEC | **SEC-005** Calibration Photos Are Not Stored | Planned (2.9.0) |
| PER | **PER-004** Correction-Table Build Time & Hot-Render Cost | Planned (2.9.0) |

**Testfälle** (EPF-TST-001, `tests/test_calibration.py` noch zu schreiben): **TC-FR-038** (storage
round-trip; `measure()` auf synthetischer Karte; Outlier; 8 Eck-Reihenfolgen; Card-Render;
`/download` one-shot; additive-Guard `on=false` = byte-identisch; Remap-Guard {0,1,2,3,5,6};
beide Algorithmen) · **TC-FR-039** (Determinismus, `strength=0` Off-Switch, LUT-Vektorisierung,
Floyd ≠ Atkinson, LRU ≤ 4, Fallback) · **TC-IFR-006** · **TC-NFR-011** · **TC-SEC-005** ·
**TC-PER-004**. Zählstand nach 2.9.0: **39 FR / 11 NFR / 6 IFR / 5 SEC / 4 PER = 65 Req, 70 Fälle**.
Die Live-**pytest**-Suite (342 offline + 8 live) wächst erst, wenn `tests/test_calibration.py` land
→ dann **L0 neu grün** + **EPF-RPT-001** + **AGENTS.md** Zählzahlen neu aufschlagen (AGENTS.md-Gotcha).

---

## 13 · Handover-Checkliste (für den weiterentwickelnden Entwickler)

> Reihenfolge: (1) `cpy.pyx` additiv, (2) `calibration.py`, (3) `imaging`-Zusätze, (4) `app.py`
> Routen + `active_palette`, (5) `settings.html`, (6) `tests/test_calibration.py`, (7) Version.
> **Phase 1** = (1)→(6) ohne Korrekturtabelle. **Phase 2** = Tabelle + Modi (optionaler 2. Schritt).

### 13.1 `cpy.pyx` (additiv, 100 % rückwärtskompatibel)
- `convert_image(image, strength, palette=None)` und `convert_image_atkinson(image, strength, palette=None)`:
  `palette` = 6×3, Werte **0..1** (bei 0..255 → `/255`). `palette=None` → heutige hartkodierte
  `epd_colors` (byte-identischer Pfad, 7.1). Der Floyd/Atkinson-Kern ändert sich **nicht** – nur die
  Referenz-Farb-Tabelle wird zur Laufzeit übergeben.
- **NEU** `convert_indices(image, palette, strength)` und `convert_indices_atkinson(image, palette, strength)`:
  liefern das **uint8-Index-Array (0..5)** statt farbigem RGB – **nur für den kalten
  Tabellen-Vorwärtsgang** (`_panel_mean` braucht Indizes; s. §1.1). Heißer Render bleibt farbig + Remap-Repack.
- `.so`-Rebuild: Docker-Build macht es (`setup.py build_ext --inplace`); lokal nur für den Import.
- **Guard-Test:** `convert_image(img, s)` ohne `palette` = byte-identisch zu 2.8.0 (TC-FR-038 #7).

### 13.2 `calibration.py` (Neu, NumPy/Pillow-Port von Upstream `epf/calibration.py`)
- **Konstanten** (1:1): `NAMES=('black','white','yellow','red','blue','green')`, `MAX_SIDE=1600`,
  `CELL_CORE=0.4`, `SAMPLES=24`, `CLIPPED=0.97`, `DARK=0.03`, `GLARE=0.12`, `UNRECOGNISED=25.0`,
  `OUTLIER=8.0`, `DOT_GAIN_RANGE=(0.03,0.25)`, `BLOCKING=('unreadable','corners','unrecognised',
  'overexposed','too_dark','glare','unexpected')`.
- **Pfad:** `CALIBRATION_PATH = <config-Dir>/calibration.json` (git-ignored Bind-Mount, neben
  `config/config.yaml`).
- **Speicher:** `defaults()` (Upstream `imaging.CALIBRATED_PALETTE` + Default-`dot_gain`,
  `measured_at=None`, `default=True`) · `current()` (lesen + Validieren, malformat → `defaults()`) ·
  `version()` (Änderungsmarker = JSON von `[palette, dot_gain]` → stale-Prepare erkennen) ·
  `save(result)` (schreibt nur `palette/dot_gain/measured_at/photos_used`) · `reset()` (Datei löschen).
  Thread-Lock wie Upstream.
- **`open_photo(data)`** (SEC-005: nur Bytes → Messung, **niemals** schreiben): Decode via
  `Image.open(io.BytesIO(data), formats=PHOTO_FORMATS)`, `exif_transpose`, `convert('RGB')`, ICC→sRGB
  (`ImageCms`), → **linear** (`_to_linear`), **gebandet** auf `MAX_SIDE` (Bündel ~64/step Zeilen →
  ~580 MB-Guard bei 48 MP).
- **Messung:** `_homography`/`_around` (4 Ecken, **8 Platzierungen**) · `_cells` (Zellen-Mediane +
  Spread) · `_dot_gain` (aus Schwarz/Weiß- und Rot/Weiß-Schachbrettern) · `_read_photo(lin, corners)`
  (BLOCKING-Checks + `palette_lin` + `dot_gain`) · `measure(photos)` mit `photos = [(name, bytes,
  corners), …]` → per-Photo-Report; bei **≥3** nutzbar: Median + **Outlier** ab `OUTLIER`; ==2 →
  „disagree“-Warnung; `result = {usable, palette (0..255 sRGB8 via `_to_srgb8`), dot_gain
  (Median, sonst Default + Warnung), measured_at, photos_used, photos[]}`.

### 13.3 `imaging`-Zusätze (klein, 1:1)
- `CALIBRATED_PALETTE` (6×RGB, Referenz-Panel), `EPD_W=800`/`EPD_H=480`, `PHOTO_FORMATS=('JPEG',
  'PNG','WEBP','HEIF')`, `CARD_LAYOUT = (('black','white','yellow'), ('red','blue','green'),
  (('black','white'),('red','white'),('yellow','blue')))` – 6 Solid + 3 Schachbretter.
- `calibration_card()` → **800×480-RGB** (3×3-Grid: Zeile 1/2 = Solids, Zeile 3 = Checkerboards).

### 13.4 `app.py`
- **`active_palette`** (module global): gemessen wenn `calibration.on` sonst tuned `palette`;
  **nicht** in-place umgeschrieben. Wird an Ditherer **und** an `depalette_image`/`convert_to_hex_format`
  übergeben (gleiche 6er-Reihenfolge → Farbcodierung {0,1,2,3,5,6} unverändert).
- **`calibration_pending`** (bool, wie `last_battery_voltage`): `POST /calibration/card` setzt es.
- **`GET /download` Early-Return** (nach `batteryCap`, **vor** `latest.bmp`-Prüfung): wenn
  `calibration_pending` → `calibration_card()` → `convert_to_hex_format` → `frame.txt` liefern, Flag
  zurücksetzen (nächster Poll normal). Frame rendert das Hex – **keine Firmware-Änderung**.
- **Routen:** `POST /calibration/card` · `POST /calibration/measure` (multipart `photo` ×N +
  `corners` JSON-Liste) → `measure()` → JSON-Report · `GET /calibration` (Status) ·
  `POST /calibration/apply` (letzte Messung → `save()`) · `POST /calibration/reset`.
- **Config:** Runtime-YAML `calibration.on/palette/dot_gain/measured_at/photos_used` (global wie
  `date_overlay`); Hot-Reload via Watchdog/`update_app_config` → `active_palette` neu; **kein**
  Add-on-Option (FR-037). POST ohne Feld = gespeicherten Wert behalten (2.4.3b).
- **Phase 2:** `dithering_method` akzeptiert `calibrated_floyd`/`calibrated_atkinson`; vor dem Dither
  `corrected = img + strength·(_trilinear(table, img) − img)` (1 vektorisierter Call); Tabelle via
  `_classic_table`-LRU (Key = `(strength, palette-tuple, dot_gain, chroma, warmth, tint)`, max 4),
  **beim Apply** gebaut (7.2). `strength=0` → Fallback auf Phase 1.

### 13.5 `templates/settings.html` (englisch – nichts, was den Nutzer erreicht, darf Deutsch sein)
- Neue **Calibration-Karte** (globaler Bereich): Status (Default/gemessen, `measured_at`,
  `photos_used`, `dot_gain`) · Button **„Show calibration card on the frame“** (→ `POST /calibration/card`)
  · **Foto-Upload** + **4 Ecken markieren** (Canvas-Overlay, beliebige Reihenfolge) →
  `POST /calibration/measure` → Ergebnis-Preview (Pro-Photo-Report, Palette-Vorschau) · **Apply**/**Reset**
  · Hinweis „takes effect after saving; the frame is re-prepared“.
- **Ein Feld-Name pro Config-Key** (2.4.1); Overlay-Markup **außerhalb** `#settingsForm`; CSP +
  `POLL_INTERVALS`/`NOTIFICATION_DURATION` + Lightbox unangetastet. Phase 2: die beiden Modi im
  Dither-Selektor.

### 13.6 `tests/test_calibration.py` (offline, `tmp_path`, synthetische Karten) → TC-Abdeckung
- **TC-FR-038:** Storage-Roundtrip (save/current/reset/malformat) · `measure()` auf perfekter
  synthetischer Karte (Palette ≈ bekannt, `usable=true`, `dot_gain` in Range) · Outlier-Aussortierung
  (2. Foto) · 8 Eck-Reihenfolgen · `calibration_card()` 800×480/9 Zellen · `/download` one-shot Card
  (Early-Return) + Flag zurück · **additive-Guard** (`on=false` = byte-identisch zu 2.8.0) ·
  **Remap-Guard** ({0,1,2,3,5,6}, Slot 4 ungenutzt) · beide Algorithmen.
- **TC-FR-039:** Tabellen-Determinismus (gleicher Key = gleiche Tabelle) · `strength=0` ≈ unkorrigiert
  · LUT-Vektorisierung (Gitterpunkt = Tabellenwert) · Floyd ≠ Atkinson · LRU ≤ 4 (5. Key evictet) ·
  Fallback ohne Tabelle.
- **TC-IFR-006:** JPEG/PNG/WEBP/HEIF akzeptiert, Nicht-Bild → Fehler, 8 Eck-Ordern, **keine** Datei
  auf Disk. · **TC-NFR-011:** chunked Build (gedeckter Peak), LRU ≤ 4. · **TC-SEC-005:** nach
  `measure()` keine Foto-Datei im Data-Dir, kein Foto in Logs, nur `calibration.json`. · **TC-PER-004:**
  kalter Build begrenzt + beim Apply; heißer Render = 1 LUT-Pass; LRU ≤ 4.
- **Synthetische Karte:** aus `calibration_card()` + bekannter 6er-Palette generieren (sRGB); für
  `open_photo`/`measure` ein passendes `PHOTO_FORMATS`-Bild + 4 Ecken (reihenfolgeunabhängig).

### 13.7 Version & Doku (AGENTS.md: alles im **selben** Commit)
- `epf-eink-addon/config.yaml` `version:` **2.8.0 → 2.9.0** (Phase 1) · **CHANGELOG.md** `[2.9.0]`.
- **Doc-Roll-forward:** dieser Plan (Status), EPF-REQ-001/EPF-TST-001 (schon aktualisiert),
  `docs/test_report_aspice.md` (wenn die Suite wächst) + **AGENTS.md** Zählzahlen, sobald
  `tests/test_calibration.py` die pytest-Zahl hebt (aktuell 342 offline + 8 live = 350).
- **L0 neu grün** (212+ Fälle) ist das Release-Gate; **L1/L3** unverändert (kein Wire/Provider-Change).

---

## 14 · Ship-Order

1. **2.9.0 (Phase 1):** (13.1 cpy-Palette-Param + `convert_indices`) → (13.2/13.3 measurement +
   card) → (13.4 Routen + `active_palette`) → (13.5 UI-Karte) → (13.6 TC-FR-038/IFR-006/SEC-005) →
   L0 grün → Version-Bump. **Nur Palette** (beide Algorithmen), noch keine Tabelle.
2. **2.9.x / 3.0 (Phase 2, optional):** NumPy-Gauss-Newton-Port (`_build_classic_table` +
   `_panel_mean`/`_trilinear`/`_lab`/`_to_linear`/`_smooth_table`) + LRU + die beiden Modi +
   TC-FR-039/NFR-011/PER-004. Kann separat aktiviert/gated werden.

> **Empfehlung:** Phase 1 als 2.9.0 shippen (erster großer, voll nutzbarer Schritt – beantwortet
> 7.4 für Atkinson); Phase 2 als 2.9.x/3.0. Offene Punkte & Risiken: §10 / §9 oben.

---

## 15 · Selbstausrichtende Kalibrierung (v2.11.0) — Auto-Ausrichtung + 3×3-Karte

> **Status:** Plan (2026-11-28), noch **nicht** implementiert. **Auto + manuelles Fallback**, **Karte = 3×3**.
> Schließt die **Lücke zwischen den dokumentierten Requirements (FR-038/039, IFR-006)** — die den
> Upstream-Zustand beschreiben: **3×3-Karte, Eck-markiert, 8-Try, dot_gain aus Karos, HEIF** — und dem
> **tatsächlich geschriebenen Code** (vereinfachtes 6-Zeile/2-Karos + Blind-Resize). Neues, darüber
> hinausgehendes Feature: **automatische** Eck-Erkennung (FR-040, neu).

### 15.0 · Motivation & Ziel

- **Feldproblem (2026-11-28, `ui-shots/IMG_9041/42/43.jpg`, git-ignored):** die heute
  implementierte Messung streckt **jede** Datei blind auf 800×480 (`open_photo`) und liest **feste
  Rechtecke**. Das verlangt, die Karte fülle das Foto **randlos, achsen-parallel, frontal**. Ein
  reales Foto des Frames (**Holzrahmen + beiges Passepartout + Portrait + Perspektive/Reflexion**)
  bricht das → `POST /calibration/measure` → **400 „photo 0 does not look like the calibration card"**
  (verifiziert: 4 Ecken lesen 0–67 statt ≥231; die „weiße“ Ref-Zelle liest exakt die **Mat-Farbe**
  174,161,134). Weder Crop noch reines 90°-Drehen reichen: das **Passepartout sitzt immer im Crop**
  und die Drehung/Perspektive brechen die Rechtecke-Annahme zusätzlich.
- **Ziel:** die Messung **rahmen-agnostisch** machen — das Tool **selbst** (1) **ausrichtet** (8-Try-
  Homographie), (2) **beschneidet** (perspektivische Rectification) und (3) **analysiert eine
  Teilmenge** der Zellen (nicht 100 % nötig) — unabhängig von Rahmen/Passepartout/Landscape-
  Portrait/Drehung/Perspektive. Genau das, was **FR-038/039 schon beschreiben**.
- **Anker der Auto-Erkennung:** die **3×3-Karte mit 3 feinen Schachbrettern** (B/W, R/W, G/B). Das
  **Schwarz/Weiß-Karo** ist das detektierbarste Feature (stärkste Kanten pro Fläche + chromafrei).
- **Entscheidungen (2026-11-28, User):** Karte = **3×3**; Modus = **Auto + manuelles Fallback**.

### 15.1 · Pipeline (von → nach)

**Von (2.10.0):** `open_photo` = blind-Resize 800×480 → `_card_present` (4 weiße Ecken) → feste
Rechtecke → `measure`.

**Nach (2.11.0):**

```
Foto(bytes) ─► _decode  EXIF-transpose, ICC→sRGB, →linear, ↓MAX_SIDE=1600   [1:1 Upstream]
           ─► _auto_corners   (manuelles 'corners'-Feld gewinnt, falls geliefert)  [NEU, §15.4]
           ─► 8-Try: 4 Ecken → 4 Karten-Ecken, beste CIELAB-Fit zur Referenz        [1:1]
           ─► Homographie (4-Punkt-DLT, _homography)                                  [1:1]
           ─► _cells: 40 % Kern, linear, geblurrt (σ=1.2·px/dot), Median,
                   PARTIAL-COVERAGE (Zelle gilt, wenn ≥50 % Kern-Punkte im Foto)      [1:1 + Coverage]
           ─► Weiß-Normalisierung (÷ gemessene Weiß-Zelle)                             [1:1]
           ─► dot_gain aus den 3 Karos (B/W + R/W; G/B als Prüfausreißer)             [1:1]
           ─► Mehrfotos: Median; Ausreißer (≥OUTLIER) + BLOCKING-Probleme             [1:1]
           ─► {palette, dot_gain, per-Foto problems/coverage/fit/glare/white_level}
```

- **Degradationskette** pro Foto: (1) manuelles `corners` (falls geliefert) → (2) **auto** (B/W-Karo)
  → (3) auto-Fallbacks (farbige Karos / 6 Farbblöcke) → (4) `problems += ['auto_failed']`, Foto wird
  verworfen. Liefert **kein** Foto ein brauchbares Ergebnis → Server antwortet `usable=false` +
  **konkrete** Meldung („Auto-Ausrichtung fehlgeschlagen — bitte die 4 Ecken manuell setzen") und die
  UI öffnet das **manuelle Eck-Setzen** (FR-038-Mechanik, §15.5).
- **Rückwärtskompatibilität:** ein **randloses, Landscape-Frontal-Foto** ohne `corners` wird über die
  Auto-Pipeline korrekt gemessen (die Karos sind dann trivial erkennbar) — „Karte füllt das Bild“
  bleibt als Sonderfall enthalten, braucht aber keinen eigenen Code-Pfad mehr.

### 15.2 · Karte → 3×3 (FR-038 wie dokumentiert)

```
schwarz   weiß     gelb
rot       blau     grün
B/W-Karo  R/W-Karo G/B-Karo      (feine Schachbretter)
```

- `calibration_card(palette)` rendert das **3×3** (statt heute 6-Zeile + 2 Karos). Die 3 Karos =
  (a) Detection-Anker, (b) dot_gain (B/W, R/W), (c) Prüfausreißer (G/B).
- Reihenfolge bleibt **schwarz,weiß,gelb,rot,blau,grün** = Firmware-Codes {0,1,2,3,5,6}, **Slot 4
  frei** — **6-Farben-Invariante** (AGENTS-Gotcha) bleibt unangetastet.
- Die 4 **weißen Eck-Marker** der heutigen Karte **entfallen** (Lokalisierung übernehmen Karo-Detection
  + 8-Try). `CORNERS`/`CORNER_SIZE`/`CORNER_WHITE_TOL`/`_corner_is_white`/`_card_present` werden
  **ersetzt** (nicht behalten) — sie waren der Auslöser des 400.

### 15.3 · Funktionen in `calibration.py` (portieren / neu / vorhanden)

**1:1 aus Upstream `epf/calibration.py` portieren** (NumPy/Pillow/ImageCms — **kein OpenCV, kein
Numba → alle 5 Archs**):

| Funktion | Zweck | Status |
|---|---|---|
| `open_photo` → `_decode` | EXIF-transpose, ICC→sRGB, →linear, ↓1600, **HEIF** | neu (ersetzt Blind-Resize) |
| `_homography(src,dst)` | 4-Punkt-DLT (SVD) | neu |
| `_around(pts)` | 4 Punkte ringförmig ordnen | neu |
| `_cells(lin,H)` | Zell-Abtastung via Homographie, **40 % Kern**, Median, **Partial-Coverage** | neu (+Coverage) |
| `_dot_gain(rel)` | aus den 3 Karos | neu |
| `_read_photo(lin,corners)` | 8-Try + Fit + BLOCKING-Checks | neu |
| `measure(photos,corners=None)` | Median + Ausreißer + Report | **umgeschraubt** |
| `CLIPPED/DARK/GLARE/UNRECOGNISED/OUTLIER/BLOCKING` | Schwellenkonstanten | neu |

**Schon vorhanden (Phase 2, wiederverwenden):** `_to_linear`, `_lab`, `defaults/current/save/reset`.

**NEU (das eigentliche 2.11.0-Feature):** `_auto_corners(lin) → 4 Ecken (Foto-Koords) | None`
(§15.4); `_card_features(lin)` (Luminanz/Chroma/High-Pass-Masken); `coverage` pro Zelle im Report.

**Karte:** `calibration_card` → 3×3 (§15.2); `_fill`/`_checkerboard` wiederverwendet (Karo-Kellengröße
passend zur 3×3-Geometrie).

### 15.4 · `_auto_corners()` — NumPy-only-Detection (kein OpenCV)

Eingabe: linear-RGB-Array `lin` (dekodiertes Foto). Ergebnis: die 4 Karten-Ecken **im Foto** oder `None`.

1. **Luminanz** `L = 0.2126R+0.7152G+0.0722B`, **Chroma** `C = max(R,G,B)−min(R,G,B)` (linear).
2. **High-Pass** `hp = |L − GaussianBlur(L, σ_hp)|`, `σ_hp ≈ 1` (Foto-Grid). **Hochfrequenz-Maske**
   `hf = hp > τ_hf` (τ_hf z. B. via Otsu auf `hp` → belichtungsrobust).
3. **B/W-Karo isolieren:** `bw = hf & (C < τ_c)` (τ_c klein → chromafrei). `bw` ≈ rechteckig →
   **Bounding-Box → 4 Ecken** (Foto-Koords). Diese ↔ die 4 bekannten Karten-Koordinaten der B/W-Zelle
   (untere linke Zelle `(0,⅔) … (⅓,1)`).
4. **8-Try:** die 4 erkannten Ecken auf die 4 bekannten Karten-Ecken in **8 Weisen** mappen (Drehung/
   Spiegelung unbekannt) → je eine Homographie → `_cells`+Weiß-Norm → **beste CIELAB-Fit** zur Referenz-
   Palette gewinnt (exakt Upstreams `_read_photo`-Auswahl). → **Drehung/Spiegelung automatisch aufgelöst.**
5. **Fallbacks** (falls `bw` leer/zu klein — Karo vom Passepartout verdeckt):
   - **farbige Karos:** `hf & (C ≥ τ_c)`, in die dominante Farbe clustern → R/W- und G/B-Karo →
     deren Ecken (bekannte Karten-Position: untere mittlere/rechte Zelle).
   - **6 Farbblöcke:** große, gesättigte Blobs (Hue = den 6 Farben) → 6 Korrespondenzen →
     **RANSAC-artige** Homographie (min. 4 Punkte, überbestimmt) → Fit.
6. `None` → `auto_failed` (das Foto wird verworfen; der Request kann andere Fotos/`corners` liefern).

> **Warum B/W-Karo primär:** einzig chromafreies, hochfrequentes, großflächiges Feature auf der Karte
> → gegen Beleuchtung/Weißabgleich/Reflexion robust. Farbige Karos + Farbblocks = Reserve. **8-Try**
> macht die Richtung der 4 Ecken egal.

### 15.5 · UI (`templates/settings.html`, englisch)

- **Auto-first:** User macht **3–8 Fotos** (beliebiger Winkel/Drehung/Rahmen) → **Upload & measure**.
  Antwort zeigt **pro Foto** Status + `coverage`/`fit`/`glare` + die **verwendete** (median) Palette
  (Vergleichstabelle wie Upstream `calibResult`).
- **Manuelles Fallback:** ist `usable=false` wegen `auto_failed` → Button **„Mark corners manually“**
  öffnet das (aus Upstream portierte) **Modal** mit `<img>` + SVG-Overlay: **4 Ecken tippen, beliebige
  Reihenung, pro Foto** (FR-038), dann erneut senden (mit `corners`-Feld). Default bleibt **Auto**;
  manuell ist ein optionaler Zweitweg.
- Bestehende Calibration-Karte/Kontrollen bleiben; **CSP, Poll-Intervalle, Lightbox, „Feldname nie 2×“**
  (2.4.1) und „Form sendet immer seine Controls“ (2.4.3b) bleiben unangetastet.

### 15.5.1 · Status- & Fehlermeldungen (aussagekräftig, englisch)

> Regel: **jede** Server-Antwort muss im UI eine **menschliche, eng**lische**
> Meldung mit Konkretem Fehlergrund + Remedy** ergeben — nie nur „failed“. Der
> Server liefert die **Maschinen-Tokens** (`problems[]` + `coverage`/`fit`/`glare`), die **UI
> übersetzt** sie an **einer Stelle** (JS-`PROBLEM_TEXT`) → i18n-tauglich, ein Ort.

**Pro-Foto-Status (Liste `photos[]`, nach Upload):** je Foto eine Zeile
`[name] — used / excluded: <Grund>`. Grund = Übersetzung des (dominanten) `problem`-Tokens:

| Token (Server) | Bedeutung | UI-String (englisch) — Fehlergrund + Remedy |
|---|---|---|
| `unreadable` | nicht dekodierbar | “could not be read — unsupported or corrupt file” |
| `corners` | manuelle Ecken kein gültiges Viereck | “marked corners don’t form a valid card region — re-mark them on the coloured grid” |
| `auto_failed` | Auto-Ausrichtung misslungen | “auto-alignment couldn’t find the card — mark its four corners manually” |
| `unrecognised` | beste 8-Try-Plazierung > UNRECOGNISED | “the card’s colours don’t match the panel — check the corners sit on the card and it’s in view” |
| `overexposed` | Weiß-Zelle clippt > CLIPPED | “overexposed — the white cell is blown out; shade the panel or lower the phone brightness” |
| `too_dark` | Weiß < DARK | “too dark — the panel is underexposed; improve the lighting or raise brightness” |
| `glare` | Reflexion (Zellen-Kern variiert > GLARE) | “glare — a reflection is on the panel; change your position/angle to kill it” |
| `unexpected` | Farbe wie eine andere Palette-Farbe | “a cell reads like a different colour — likely a full-cell reflection or occlusion” |
| `dot_gain_range` | dot_gain ∉ [0.03,0.25] | “dot gain out of range — the checkerboards couldn’t be measured cleanly” |
| `outlier` | weicht von Median der Fotos ab | “disagrees with the other photos — excluded” |
| `low_coverage` | eine benötigte Zelle < 50 % gedeckt | “some cells are out of frame — photograph the card more fully” |

**Aggregierter Status (Banner):**
- **`usable=true`** → grünes Banner: **“Calibration measured from {photos_used} of {n} photo(s).
  Apply to save.”** + die Pro-Foto-Liste (used/excluded + Grund) + **Vergleichstabelle**
  (vorher/nachher je Farbe, `dot_gain`).
- **`usable=false`** → rot/amber Banner mit **dominantem** Grund (Häufigster nicht-blockierender
  `problem` über alle Fotos) aus der Tabelle + CTA-Button **„Mark corners manually“** (öffnet das
  Fallback-Modal) — oder, falls nur `low_coverage`: „photo the card more fully“.
- **`400` (Request-Formalfehler)** → konkrete Meldung: „Select 3–8 photos of the card.“ bzw.
  „The number of marked corners doesn’t match the number of photos.“

**Aktionen (Erfolg/Fehler):**
- **Apply** (`POST /calibration/apply`): Erfolg → “Calibration saved — the frame now uses your
  panel’s measured colours.”; `nothing_measured` → “Measure photos first.”; `write_failed` →
  “Saving failed (disk).”
- **Reset**: “Reset to the default panel colours.”
- **„Show card on the frame“** (`POST /calibration/card`): “Card queued — it appears on the frame at
  its next wake-up (up to {wakeup_interval} min). Photograph it 3–8 times.”
- **Fehlende `coverage`** pro Zelle im Resultat-Panel (kleine Balken/Prozent) → zeigt dem User, **welche
  Zellen wirklich zählen** („Untermenge reicht“). 

**Implementierungs-Notiz:** die Strings leben **nur** in `settings.html` (eine `PROBLEM_TEXT`-Map +
Banner-Logik). Server-seitig gibt es nur die Tokens → die **Testbarkeit** bleibt (Server liefert
`problems[]`; der UI-Test prüft, dass jede Token-Zeile einen Eintrag in `PROBLEM_TEXT` hat und der
Banner-Text für `usable=true/false/400` gesetzt ist — kein fester Text im Python, außer die
maschinenlesbaren Tokens).

### 15.6 · Wire-Contract (Änderung `app.py`)

- `POST /calibration/measure`: `photo` (1..8 Dateien) **+ optional** `corners` (JSON-Liste, 1 Eintrag/
  Foto, je 4 Ecken als 0..1-Anteile, **beliebige Reihenung**; darf leer fehlen). → `measure(photos, corners)`.
- Response (reichere Form wie Upstream): `{usable, palette, dot_gain, warnings, measured_at,
  photos_used, photos:[{name, used, problems[], coverage{}, palette, dot_gain, fit, white_level, glare}]}`.
- `POST /calibration/card`, `/calibration/apply`, `/calibration/reset`, `GET /calibration` **unverändert**
  (schon da). `/download`-Einmal-Karten-Zweig unverändert (nutzt jetzt die **3×3**).
- `PHOTO_FORMATS = ('JPEG','PNG','WEBP','HEIF')` (HEIF via schon vorhandenes `pillow-heif`).

### 15.7 · Teildarstellung („Untermenge reicht")

- `_cells` wird auf **Partial-Coverage** gelockert: eine Zelle gilt, wenn **≥ 50 %** ihrer Kern-
  Abtastpunkte **innerhalb des Fotos** liegen (sonst heute: Abwurf).
- **Bedingung für ein gültiges Ergebnis:** **Weiß + die 6 Farben + ≥ 1 Karo** (für dot_gain) gedeckt.
  Fehlende Zellen → `coverage: 0`, nicht in den Median einbezogen; `dot_gain` nur, wenn ≥1 (B/W **oder**
  R/W) Karo gedeckt, sonst Default `DOT_GAIN` + `warnings:['dot_gain_default']`.
- Pro-Foto-Report bekommt `coverage` pro Zelle (0..1) → User sieht, was zählt.

### 15.8 · Tests (L0 offline; L1/L3 unverändert)

**Synthetisch** (in `tmp_path` generiert, deterministisch): eine Referenz-Karte (bekannte `palette` +
`dot_gain`) → „Foto“ simulieren durch (a) kein Rahmen, (b) Rahmen + **beiges Passepartout** + Rand,
(c) **90°-Portrait-Drehung**, (d) **milde Perspektive** (perspektivischer Warp), (e) **nur Untermenge**
(Karo + Teil der Farben, Rest abgeschnitten). → `measure` muss in jedem Fall ≈ Referenz-Palette
(CIELAB-Diff < `UNRECOGNISED`) + `dot_gain` ≈ Referenz liefern.
**`_auto_corners`-Unit:** auf (a)…(e) die 4 Ecken finden (±Toleranz); auf **Nicht-Karte** (Raum) → `None`.
**`measure`-Kombinatorik:** 8-Try (rotierte/spiegelnde Karten) → richtige Orientierung gewinnt; **Multi-
Foto-Median**; **Ausreißer** (1 von 3 falsch) verworfen; **BLOCKING** (`overexposed`/`too_dark`/
`glare`/`unexpected`/`unrecognised`) pro Fall.
**HEIF (IFR-006):** kleines HEIF-Fixtur wird dekodiert.
**3×3-Karte:** `calibration_card` rendert 3×3; 3 Karos + 6 Farben an den erwarteten Stellen; **6-Farben-
Invariante** (Slot 4 frei) bleibt.
**Akzeptanz (echte Fotos, opt-in):** die 3 Feld-Fotos (`ui-shots/IMG_9041/42/43.jpg`, **git-ignored**)
werden von einem **skip-if-absent**-Test (Muster wie L1) durch `measure` gejagt → muss `usable=true` +
≈ Panel-Palette liefern. In CI (ohne Fotos) **auto-skip**. **→ der Bug-frei-Test gegen exakt das Feldproblem.**

**TC-IDs:** **TC-FR-038** (faithful Measure: Eck-markiert → korrekte Palette/dot_gain; 8-Try; Median;
Ausreißer; BLOCKING-Set) + **TC-FR-039** (Korrekturtabelle — unverändert) + **NEU TC-FR-040**
(Selbstausrichtung: synth. a–e + Akzeptanz-Fotos + `auto_failed`→manuell). IFR-006/SEC-005/PER-004/
NFR-011: unverändert (HEIF / keine Speicherung / Korrektor-Memory / -Latenz gelten weiter).

### 15.9 · Anforderungen & Testfälle (ASPICE-Deltas, im Ship-Commit)

- **NEU FR-040 (Automatic Card Alignment):** „The system SHALL locate the calibration card’s four corners
  **automatically** from the card’s checkerboard/colour features (NumPy-only, no external CV deps) and
  **rectify** the photo by homography, trying all 8 placements, so a framed/matted/rotated/angled phone
  photo — or a **subset** of the card — measures correctly **without the user marking corners**; the
  **manual** corner-marking of FR-038 SHALL remain available as a fallback when automatic detection fails.
  Photos are still never stored (SEC-005).“
- **IFR-006:** Ergänzungs-Satz „corners optional (auto-detected)“ — Formate/JPEG..HEIF bleiben.
- **FR-038/039:** *Beschreibung* schon korrekt (3×3/8-Try/HEIF/dot_gain); **Traceability**-Spalte wird
  aktualisiert (heute verweist sie auf den nicht-geschriebenen Zustand), `Status` → **implemented**.
- **TC-FR-040** (Test Case-Block): Prä/Post-Bedingungen, Testdaten (synth. a–e + `ui-shots`-Fotos),
  Erwartet (`usable=true`, Palette ≈ Panel, `dot_gain`, `coverage`, 8-Try-Auswahl), Fehlfall (`None`/
  `auto_failed` → manuell), Abdeckung → FR-040 (+ IFR-006, SEC-005). **Falls** ein Feld-Foto in CI fehlt →
  skip, nicht red.

### 15.10 · Risiken & bewusste Abweichungen

- **Auto-Detection ist der neue, risikoreichste Teil** (Upstream setzt manuelles Marking voraus). Mitig.
  via (i) B/W-Karo = robustester Anker, (ii) 8-Try + CIELAB-Selektion, (iii) Fallback-Kette, (iv)
  **manuelles Fallback** als Sicherheitsnetz, (v) synthetische Tests a–e + die 3 echten Fotos.
- **Kein OpenCV/Numba** (Arch-Beschränkung) → Detection/Rectification in reinem NumPy; das ist der
  bewusste Unterschied zu einem cv2-basierten `findChessboardCorners` (der Archs 3/5 brechen würde).
- **HEIF** braucht `pillow-heif` (schon in `requirements.txt`) + HEIF-Dekodierung pro Arch in den Base-
  Images; falls ein Arch keine HEIF-Wheel hat → die **andren** Formate (JPEG/PNG/WEBP) funktionieren
  weiter, nur HEIF wird dort abgewiesen (Doku + `PHOTO_FORMATS`-Test).
- **Karten-Wechsel** (6-Zeile→3×3): die heute gelieferte `calibration.json`/Referenz-Palette bleibt
  gültig (gleiche 6-Farben-Reihenfolge); nur die **Karten-Grafik** ändert sich → kein Breaking Change
  für gespeicherte Kalibrierungen.

### 15.11 · Version & Doku (alles im **selben** Commit — AGENTS-Discipline)

- `config.yaml` `version:` → **2.11.0** (neues Feature → minor); `CHANGELOG.md`-Eintrag `[2.11.0]`.
- **Version-referenzierende Doku** rollen im selben Commit: `TESTSPEC.md`/`ANALYSE.md` `Stand: v2.11.0`,
  Testfall-Zahlen (aktuell **381 offline + 12 live = 393**) + neue FR/TC-Nummern; `docs/test_report_aspice.md`
  (Fallzahlen) + `AGENTS.md` (Version + 2.11.0-Referenz). **Bump ohne Changelog/Doku = Defekt.**
- **README:** Abschnitt „Panel colour calibration“ um **auto-alignment** + „Untermenge reicht“ + manuellen
  Fallback erweitern (englisch).
- **`ui-shots/`** (Feld-Fotos) bleibt **git-ignored** — Test liest sie opt-in aus dem git-ignored Pfad,
  nie committen (Privatsphäre + Repo-Größe).

### 15.12 · Ship-Order / Meilensteine (2.11.0)

1. **Karte** `calibration_card` → 3×3 (6 Farben + 3 Karos); 6-Farben-Invariante-Test.
2. **`_decode`** (EXIF/ICC/linear/↓1600/HEIF) + Konstanten (`CLIPPED/…/BLOCKING`).
3. **Mess-Kern** 1:1: `_homography`/`_around`/`_cells`(±Coverage)/`_dot_gain`/`_read_photo`/`measure(…,corners)`.
4. **`_auto_corners`** (+ `_card_features`): B/W-Karo → 8-Try → Farbkaro/Farbblocks-Fallback.
5. **`app.py`**: `/calibration/measure` nimmt optionales `corners`; Response reichert sich.
6. **UI**: Auto-first + „Mark corners manually“-Fallback-Modal (portiert).
7. **Tests**: synth. a–e + `_auto_corners`-Unit + 8-Try/Median/Ausreißer/BLOCKING + HEIF + **Akzeptanz**
   (die 3 Feld-Fotos, skip-if-absent).
8. **Docs/Doku-Commit** (FR-040, IFR-006-Note, FR-038/039 Status/Traceability, TC-FR-040, Version roll
   2.11.0, README, CHANGELOG).
9. **L0 grün** (Docker-Testbild) → **L1** (unchanged, opt-in) → **L3** (Prod-Smoke) → **L4** (Feld:
   User kalibriert sein gerahmtes Panel über die 3 Feld-Fotos).

### 15.13 · Offene Punkte / Next

- τ-Werte (τ_hf, τ_c) werden **empirisch an den 3 Feld-Fotos** + synth. Karten kalibriert (kein Magic
  Number im Code, sondern getestete Schwellen).
- HEIF-Wheel-Verfügbarkeit **pro Arch** in den Base-Images prüfen (falls fehlend → HEIF nur dort ab,
  Doku).
- **Empfehlung:** §15 als **2.11.0** shippen; die 3 Feld-Fotos als hartes **Akzeptanz-Gate** vor dem
  Tag. Offene Punkte & Risiken: §15.10.

### 15.14 · Definition of Done (für den weiterentwickelnden Entwickler)

> **Status (2026-11-30):** **umgesetzt & L0 grün (388 passed, 13 skipped).** `calibration.py` (Blöcke 1–6: 3×3-Karte, `_homography`/`_auto_corners`/`_cells`/`_read_photo`(8-Try+Median+Blocking), `open_photo` poly/HEIF/EXIF), `app.py` (`/calibration/measure` + optionale `corners`), UI (`PROBLEM_TEXT`, Pro-Photo-Status, Ecken-Modal), `tests/test_calibration.py` (Geometrie-Fälle + Feld-Foto-Akzeptanz, skip-if-absent) — alles grün. **Offen: L1/L3-Re-Run + L4-Feldkalibrierung (User markiert einmal die 4 Ecken) + Commit.**

**2.11.0 ist fertig**, wenn **alle** gelten:
1. **L0 grün** (`Dockerfile.test`): der erweiterte `tests/test_calibration.py` läuft durch, inkl. der
   neuen synthetischen Fälle (a–e), dem `_auto_corners`-Unit, der 8-Try/Median/Ausreißer/BLOCKING-
   Abdeckung und der **`PROBLEM_TEXT`-Vollständigkeits-UI-Test**.
2. **Akzeptanz-Gate:** die 3 Feld-Fotos (`ui-shots/IMG_9041/42/43.jpg`) liefern über `measure`
   `usable=true` + ≈ Panel-Palette. **Fehlschlag = nicht releasbar.** (In CI: auto-skip.)
3. **Rückwärtskompatibilität:** `calibration.on=false`/`palette=None` bleibt **byte-identisch**
   (die bestehenden L0-Tests für den unkalibrierten Pfad laufen weiter grün).
4. **Doku im selben Commit** (AGENTS-Disziplin): `config.yaml`→`2.11.0` + `CHANGELOG.md`-Eintrag +
   `FR-040`/`TC-FR-040`/`IFR-006`-Note/`FR-038·039`-Status + `TESTSPEC.md`/`ANALYSE.md` `Stand`-
   Zeilen + Fallzahlen + `AGENTS.md`-Versionsreferenz + README-Calibration-Abschnitt.
5. **L1** (opt-in, realer Immich/ComfyUI) unverändert grün/skippbar; **L3** Prod-Smoke `/health` +
   `/download` OK; **L4** Feld: User kalibriert sein gerahmtes Panel.

**Wie man weitermacht (kurz):** alle neuen Funktionen leben in `epf-eink-addon/calibration.py` (
`_decode`, `_homography`, `_around`, `_cells`, `_dot_gain`, `_read_photo`, `measure(…,corners)`,
`_auto_corners`), die 3×3-Karte in `calibration_card`, die Routen in `app.py` (`/calibration/measure`),
 die UI in `templates/settings.html` (`PROBLEM_TEXT` + Fallback-Modal), die Tests in
`tests/test_calibration.py`. `ui-shots/` bleibt git-ignored. τ-Werte aus §15.13 empirisch kalibrieren. 

---

## 15.15 v2.11.1 — echte-Panel-Fehler: sRGB-Inverse + palettenunabhängige Orientierung (Protokoll)

**Anlass:** Die 3 Feldfotos (IMG_9044/45/46) lieferten `Underexposed` + `Glare` + `not
recognised`, obwohl die Karte sauber zu sehen war. Zwei **unabhängige** Defekte, die die Offline-Suite
verdeckt hatte, weil sie nur mit der **PURE-Referenz-Palette** testete:

**Defekt 1 — kaputte sRGB-Inverse (`_to_srgb`).** `_to_srgb` hatte den Schwellwert
`_SRGB_PIECE=0.04045` (der sRGB→linear-Wert) auch für die inverse Richtung (linear→sRGB) verwendet.
Korrekter linear→sRGB-Schwellwert ist **0.0031305**. Folge: jeder **dunkle** Kanal (linear
0.003…0.04) lief die `12.92*c`-Statt der Potenz-Branch → ~30 zu hell (ein schwarzes Feld las wie ein
blau-graues Midtone). Fix: neuer Konstante `_SRGB_PIECE_INV=0.0031305` in `_to_srgb`. Betrifft die
**genau gemessene Palette** (FR-038-Accuracy) — ohne Fix wäre jede Kalibrierung auf einem echten
(dunklen) Panel systematisch verschoben gewesen.

**Defekt 2 — Orientierung per CIELAB-Fit gegen PURE.** Die 8-Ecken-Permutation wurde per „welcher Fit
an die PURE-Referenz ist am besten“ gewählt. Das ist für eine **nicht-PURE** Palette (also genau das,
wofür Kalibrierung da ist) **unzuverlässig**: ein echter Panel-6-Farb-Satz kann zwei Vertauschungen
gleichermaßen „gut“ aussehen lassen → **stille Farbvertauschung** (z. B. Schwarz↔Gelb). Fix: die 3
Schachbretter werden jetzt mit **3 verschiedenen Raumbereitschaften** gezeichnet (Schwarz/Weiß feinst,
Rot/Weiß mittel, Gelb/Blau gröbste), und die Permutation, die sie in **streng absteigender
Frequenz-Reihenfolge** liest, gewinnt. Das Signal ist **farbabhängig** und in **Karten-Koordinaten**
verankert (unabhängig von der Display-Drehung) → bricht Rotation **und** Spiegel auf einen Schlag. Die
CIELAB-Übereinstimmung bricht nur noch Nahe-Unentschieden. Regression:
`test_real_panel_palette_is_usable` (Karte mit echtem, chroma-verschobenem Panel-Palette an der Wand,
per Ecken → `usable=True` + korrekte Palette).

**Schwellwerte für ein dunkles, echtes Panel:** `MIN_WHITE 0.50 → 0.20` (reales Weiß liest ~0.35–0.45
linear), `UNRECOGNISED 25 → 75` CIELAB (ein reales Panel liegt legitime ~50 von PURE entfernt).
Über-/Unterbelichtungserkennung bleibt für die PURE-Karte intakt.

**Ergebnis:** synthetische framed-Karten (0° und 90°, nicht-PURE Palette) lesen exakt; die 3 Feldfotos
brauchen nur noch **präzise Ecken-Klicks + Glare-freie Aufnahme** (der Nutzer klickt die echten
Karten-Ecken im Modal). **L0: 389 passed / 13 skipped (grün).** Release v2.11.1: `config.yaml` Bump +
`CHANGELOG` + `FR-040`/`TC-FR-040` (Frequenz-KEY + sRGB-Fix + Schwellwerte) + `TESTSPEC`/`ANALYSE`
`Stand` v2.11.1 + Fallzahl 389/397 + `AGENTS.md` + `docs/test_report_aspice.md`-Totale — alles im
gleichen Commit. **Kein Wire/Provider-Change, kein Firmware-Change** (Farbcodes `{0,1,2,3,5,6}`, 6-Farben-
Invariant, `palette=None` byte-identisch).

---

## 15.16 v2.11.2 — Kalibrierung funktioniert auf **reale** Fotos (Protokoll)

**Ausgang:** Feldtest an der echten Spectra-6 (gerahmte Karte, 90° gedreht, auf texturiertem
Wand-/Holz-Hintergrund) lieferte mit 2.11.1 **keine verwertbare Palette**.

**Drei Defekte, drei Fixes:**

1. **Orientierungs-KEY.** Der 2.11.1er Frequenz-Key (Schachbretter nach Raumfrequenz ordnen) bricht auf
   einem echten e-paper-Foto: das **feine** Schachbrett (12 px) verliert nach dem Mess-Blur (σ≈1.9) einen
   Großteil seiner Übergänge (Transition-Zahl ~104 → ~57), sodass die Frequenz-Reihenfolge
   `bw > rw > yb` unzuverlässig/umgekehrt ist → die 6 Farben kommen in die **falschen Zellen**. Fix:
   **Helligkeits-Extrem-Key** — auf *jedem* Panel (auch non-PURE) ist die **Weiß-Zelle die hellste** und
   die **Schwarz-Zelle die dunkelste** solide Region. Nur die korrekt orientierte Permutation erfüllt
   beides zugleich → bricht Rotation **und** Spiegel auf einen Schlag, **palettenunabhängig** (genau das,
   was die CIELAB-vs-PURE-Fit *nicht* kann). Auswahl bleibt Ranking (bestes `(orient_score, -fit)`); der
   CIELAB-Fit bricht nur noch Nahe-Unentschieden. Regression:
   `test_rotated_nonpure_panel_orientation` (90°-rotierte non-PURE-Karte → korrekte Palette).
2. **Glare wird weiche Warnung, kein Hard-Fail.** Eine Zelle mit weiter Streuung (Glare-Punkt) markierte
   bisher das ganze Foto als unbrauchbar, auch wenn ihr Median-Farbwert korrekt war. Jetzt
   disqualifizieren nur `overexposed`/`too_dark`/`unexpected` (`_BLOCKING`); `glare` wird im UI gemeldet,
   zählt aber trotzdem in den Median. (`GLARE` 0.15 → 0.22, seltener Spurious-Notes.)
3. **Modal-Bild rendert jetzt.** Der manuelle Ecken-Modus zeigte ein kaputtes Bild (`blob:`-Object-URL,
   lädt im HA-Ingress-Panel nicht → „0 of 4 corners placed“). Fix: **base64-Data-URL** (FileReader, lädt
   immer) + `max-height:62vh`, damit ein Hochform-Foto ins Modal passt.

**Verifikation an den 3 echten Fotos:** **Auto-Pfad** liefert jetzt eine verwertbare Palette (nur
`glare`-Notes; bei 2.11.1 war es `auto_failed`/`unexpected`), weil die Karte beinahe den ganzen Rahmen
füllt und der Offset-Grid trotzdem „Weiß=hellste/Schwarz=dunkelste“ trifft; **Manueller Pfad** (4 Klicks)
liefert `usable=True` mit allen 6 Farben in den richtigen Zellen. **L0: 390 passed / 13 skipped (grün)**
(398 gesamt = 390 offline + 8 live).

**Release v2.11.2** (Patch, Bugfix): `config.yaml` → 2.11.2, `CHANGELOG`, `FR-040`/`TC-FR-040`
(Helligkeits-Extrem-Key, glare nicht-blockierend, Modal-Data-URL), `TESTSPEC`/`ANALYSE` `Stand` v2.11.2,
Fallzahl 390/398, `AGENTS.md`, `docs/test_report_aspice.md`-Totale — alles im selben Commit.
**Kein Wire/Provider/Firmware-Change** (Farbcodes `{0,1,2,3,5,6}`, 6-Farben-Invariant, `palette=None`
byte-identisch). L1/L3: unverändert (nur Eingangsseite); **L1 vor dem Tag-Schnitt re-fahren**
(last-bearing Gate).

## 15.17 v2.11.3 — Kalibrierungs-**UX** funktioniert im Feld (Protokoll)

**Ausgang:** Feldtest mit 2.11.2 in HA. Die Messung *lieferte* eine verwertbare Palette, aber drei
UI-Defekte machten das unbrauchbar/schwer zu lesen:

1. **„Needs attention“ trotz Erfolg.** Die UI las pro Foto `p.usable`, aber der Server sandte nur
   `excluded` (kein `usable`-Feld) → `p.usable` immer `undefined` → **jedes** Foto wurde rot „Needs
   attention:“ gemalt, selbst die guten. Die 3 Fotos mit nur `glare` sahen wie ein Fehlschlag aus, obwohl
   der Status oben „Measured 3 photos … click Apply“ sagte. **Fix:** Server sendet jetzt pro Foto
   `usable`; die UI zeigt ein Foto mit nur weicher (nicht-blockierender) Warnung als **„OK – note: …“**
   (amber), nicht rot. (1 Zeile in `calibration.measure()` + Umformulierung in `calibRenderPhotoStatus`.)
2. **Ecken-Punkte wurden nicht angezeigt.** Im Modal landeten die 4 Klicks in `calibCornerCorners`, aber
   es wurde nie etwas gezeichnet → „4 of 4 placed“ ohne visuelle Bestätigung. **Fix:** eine
   `.corner-dots`-Layer über dem Bild zeichnet die 4 Ecken als **nummerte rote Marker (1–4)**
   (`calibDrawCorners()`), neu gezeichnet bei jedem Klick + bei Foto-Wechsel.
3. **1 vs. alle Fotos.** `calibRemeasureWithCorners` setze Ecken nur für *ein* Foto; die anderen blieben
   `auto` → schlugen an einem gerahmten Bild fehl → „hat nicht funktioniert“. **Fix:** Checkbox
   **„Apply these corners to all photos“** (standardmäßig an — gleiche gerahmte Karte); beim Ankreuzen
   werden die 4 Ecken auf **alle** Fotos gesetzt. Die Modal-Hilfe erklärt das explizit (antwortet auf
   „muss ich nur eins oder alle?“).

**Verifikation im echten Browser** (Playwright + System-Chrome gegen das 2.11.3-Image, 3 Feld-Fotos):
   * „Upload & measure“ → 3× **„OK – note: Glare on the glass …“** (amber) statt „Needs attention“;
   * im Ecken-Modal nach 4 Klicks **4 nummerierte Marker** sichtbar (`corner dots drawn = 4`);
   * „Re-measure with these corners“ (Apply-to-All an) → **„Measured 3 photos“**, alle 3 jetzt **„OK“**.

**L0: 390 passed / 13 skipped (grün)** — `rep['usable']` ist additiv, kein Test bricht; Fallzahl bleibt
390 offline + 8 live = 398 (nur UX, keine neuen Fälle).

**Release v2.11.3** (Patch, Bugfix): `config.yaml` → 2.11.3, `CHANGELOG`, `FR-040` (Ecken visuell
bestätigt + auf alle anwenden + Glare als Note)/`TC-FR-040` (Status/Aktuell + Browser-Verifikation),
`TESTSPEC`/`ANALYSE` `Stand` v2.11.3, `AGENTS.md`, `docs/test_report_aspice.md`-Delta — alles im selben
Commit. **Kein Wire/Provider/Firmware-Change** (Farbcodes `{0,1,2,3,5,6}`, 6-Farben-Invariant,
`palette=None` byte-identisch). L1/L3 unverändert; **L1 vor dem Tag-Schnitt re-fahren**.

## 15.18 v2.12.0 — Einstellungen überleben ein Add-on-**Update/Reinstall** (FR-041, Protokoll)

**Problem (Feld-Report):** Frame & Orientation (und damit *jede* Display-Einstellung) wurde nach einem
Add-on-Update zurückgesetzt — „super nervig". Kalibrierung: wohin?

**Wurzelursache.** Alle persistenten Dateien (Runtime-`config.yaml`, `calibration.json`, `photos/`)
lagen unter dem **ephemenen** Working-Dir `/app`. Das Base-Image deklariert **kein** `VOLUME`, und der
Supervisor **bindet `/app` nicht** ein → ein Update/Reinstall erzeugt den Container neu aus dem Image und
**reset stumm jede Einstellung** (deutlich sichtbar beim Frame-Flip). Verifiziert: Base-Image hat keinen
Mount unter `/app`/`/config`/`/data`.

**Fix (2.12.0, additive, wire-/provider-seitig kein Change).**
- **Ein Daten-Root** `EPF_DATA_DIR`: `config_path`, `calibration.json` (gleicher Ordner) und `photos/`
  leiten sich **alle** davon ab — nichts bleibt in der Image-Schicht.
- `run.sh` **erkennt den Supervisor-Bind-Mount** (erster Kandidat in `/proc/mounts`:
  `/data/addon_configs/epf-eink-addon`, `/data/epf-eink-addon`, `/config`, `/data`, `/mnt`); Priority:
  `data_dir`-**Add-on-Option** (HA-UI) > `EPF_DATA_DIR`-Env > Auto-Erkennung > `/app` (Fallback,
  Back-Kompatibilität). In einem leeren Container bleibt es `/app`.
- **Self-Heal + Backup:** bei jedem Speichern/Apply wird YAML+Kalibrierung nach `backup/` kopiert
  (nicht fatal); beim Start wird eine fehlende YAML aus dem Backup wiederhergestellt;
  **`GET /settings/backup`** liefert ein 1-Klick-`.tar.gz` (config+calibration), auch auf der
  Settings-Seite verlinkt → **off-Container-Backup**, ein Reinstall verliert nichts.
- **Frame & Orientation bleiben in der Runtime-YAML** (FR-037: keine Add-on-Optionen) — werden aber
  jetzt **aus dem persistenten Daten-Root wiederhergestellt** → überleben Update/Reinstall ohne die
  Settings-Seite zu verlassen.

**Verifikation.**
- Auto-Erkennung isoliert getestet: Named-Volume auf `/config` gemountet → `EPF_DATA_DIR=/config`
  (nicht-existierende Kandidaten übersprungen).
- **Update-Simulation:** Container A (landscape→portrait) **zerstört** → Container B (selbes Named-Volume)
  → **`frame_orientation: portrait` überlebt** (vor 2.12.0 verloren).
- L0 **392 passed / 13 skipped** (neu: `TestPersistentDataDir` — Pfableitung + Backup-Endpoint); keine
  Regression.
- `data_dir` ist eine der 20 Add-on-Optionen (IFR-004 `test_options_channel.py` aktualisiert: 19→20).

**Release v2.12.0** (Minor, neues Feature): `config.yaml` → 2.12.0, `CHANGELOG`, **FR-041** +
**TC-FR-041** (ASPICE), `README` (Daten-Ort/Backup/überlebt Update), `TESTSPEC`/`ANALYSE` `Stand` v2.12.0,
`AGENTS.md` (392/400, 2.12.0) — alles im selben Commit. **Kein Wire/Provider/Firmware-Change.**
