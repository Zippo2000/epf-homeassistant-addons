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
