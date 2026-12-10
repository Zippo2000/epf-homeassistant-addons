# UI-Audit — `templates/settings.html` gegen Vercel Web Interface Guidelines

> **Zweck:** Handover-Doku, damit ein (anderer) Agent die Befunde gezielt umsetzen kann.
> **Stand:** erstellt 2026-12-02 gegen Commit `7b2cc18` (v2.12.0). **Zeilennummern sind nur Hinweise** —
> der stabile Anker ist jeweils das **Element-`id` / die JS-Funktion / die CSS-Klasse**. Wenn sich
> `settings.html` ändert, per id/symbol neu lokalisieren, nicht nach Zeile.
> **Status:** ✅ **erledigt** (2026-12-03). Alle 20 Befunde umgesetzt und verifiziert: P0+P1 in 2.12.1,
> die drei Restlücken (3× Save-SVG-`aria-hidden`, inline-Fehlerbereich `#saveStatus`, dynamisches
> `theme-color`-Meta) in 2.12.3. L0 jeweils grün (392 passed / 13 skipped).

---

## 1. So wurde der Audit erzeugt (und wie man ihn neu fährt)

- **Skill:** `web-design-guidelines` (Vercel), installiert unter
  `~/.agents/skills/web-design-guidelines/` (`SKILL.md` + `references/command.md`).
- **Regel-Pin (Integrität):** `references/command.md`
  SHA-256 `d246b026f4f29b5823a9cc857f9edf3d2507002e055e32040cadeaf3b38e0234`
  (Snapshot von `vercel-labs/web-interface-guidelines` @ `434b7f91…`).
- **Neu fahren:** im Pi `web-design-guidelines`-Skill mit `templates/settings.html` aufrufen
  (`/skill:web-design-guidelines templates/settings.html`), die gebündelte `references/command.md`
  lesen, Befunde im `file:line`-Format erzeugen, dann in **diese** Datei die sich ändernden Punkte
  pflegen (nicht neu erfinden).
- Die 15 Regel-Kategorien des Skills: Accessibility, Focus States, Forms, Animation, Typography,
  Content Handling, Images, Performance, Navigation & State, Touch & Interaction, Safe Areas,
  Dark Mode & Theming, Locale & i18n, Hydration Safety, Hover & Interactive States, Content & Copy,
  Anti-Patterns.

---

## 2. Prüfungsbasis

- **Ziel-Datei:** `epf-eink-addon/templates/settings.html` (einzelne Jinja-Datei mit inline `<style>`
  + inline `<script>`; keine React-Hydration, kein CSS-Preprocessor).
- **Kontext:** eingebettetes HA-Add-on-Panel (Ingress-iframe), Dark/Light via `body[data-theme]`,
  CSP-Meta im `<head>`.
- **Konvention aus AGENTS.md:** alles in `epf-eink-addon/` ist **Englisch** (UI-Texte, Labels,
  Log-Messages). Fixes bleiben also auf Englisch.

---

## 3. Befunde

Legende: **P0** = blockiert (A11y/Kern), **P1** = sollte, **P2** = nice-to-have.
Fix = konkrester sinnvoller Schritt (nicht dogmatisch).

### P0 — Accessibility / Kern

- [x] **Ecken-Markierung ist nur-per-Geste (kein Keyboard-Pfad)** — *Accessibility: gesture needs keyboard alternative*
  - **Anker:** `#cornerImg` / `#cornerImgWrap` (Klick-Handler im IIFE im `<script>`),
    `calibLoadCornerImg`, `calibRemeasureWithCorners`, Modal `#cornerModal`.
  - **Problem:** Die 4 Kalibrierungs-Ecken werden per **Klick aufs Bild** gesetzt. Kein fokussierbares
    Element, kein Tastaturweg → für Keyboard-/Screenreader-Nutzer nicht bedienbar.
  - **Fix:** Keyboard-Alternative ergänzen. Empfohlen: (a) das Overlay `#cornerImgWrap` `tabindex="0"`
    geben + `role="button"` + `aria-label`, Pfeiltasten verschieben einen aktiven Corner, `Enter` setzt;
    **oder** (b) als Fallback 4× `number`-Inputs (X,Y je Ecke) neben das Bild, die `calibCornerCorners`
    direkt befüllen. Mindestens eine der beiden Varianten; der reine Klick bleibt als Mouse-Pfad.

- [x] **Doppelte `id="notification"`** — *Semantic HTML / ARIA*
  - **Anker:** `<div id="notification" class="notification">` (mit `<h4 id="notificationTitle">` +
    `<p id="notificationMessage">`) **und** das leere `<div id="notification"></div>` weiter unten.
  - **Problem:** Zwei Elemente mit derselben Id; `getElementById` liefert das erste; `showNotification()`
    setzt `textContent` und frisst die inneren `<h4>/<p>`.
  - **Fix:** **ein** Toast-Element behalten. Das leere `<div id="notification"></div>` nutzen (JS setzt
    schon `textContent`), die Variante mit `<h4>/<p>` entfernen; oder umgekehrt — aber nur ein `id`.

- [x] **`#notification` ohne `aria-live`** (async-Updates stumm) — *Accessibility: async updates need aria-live*
  - **Anker:** `#notification` (Toast); betroffen ebenso `#healthText`, `#calibrationStatus`,
    `#prepareStatus`, `#galleryCount`.
  - **Fix:** `#notification` → `role="status"` + `aria-live="polite"`. Für die Status-Pills/Texte mit
    häufigem Wechsel mindestens `aria-live="polite"` ergänzen (bzw. `aria-busy` bei Lade-States).

- [x] **`#cornerPhotoSelect` ohne Label** — *Forms: controls need label/aria-label*
  - **Anker:** `<select id="cornerPhotoSelect">` in `#cornerModal`.
  - **Fix:** `aria-label="Select the photo to mark"` (oder sichtbares `<label for>`).

- [x] **`#calibration_photos` (File-Input) ohne Label** — *Forms / Accessibility*
  - **Anker:** `<input type="file" id="calibration_photos" …>` in der Kalibrierungs-Card.
  - **Fix:** `aria-label="Select 3–8 photos of the calibration card"` (das sichtbare
    „Upload & measure"-Button bleibt; Input ist logisch verbunden).

- [x] **Dekorative `<svg>` ohne `aria-hidden="true"`** — *Accessibility: decorative icons hidden from AT*
  - **Anker (repräsentativ, nicht abschließend):** `.logo-mark svg`; die 5 `.nav-item svg` (Dashboard/
    Source/Display/Schedule/Gallery); die `.card-header-icon svg` (Immich/ComfyUI/…); die Inline-`svg`
    in den Buttons (Save, Reset, Prepare, Cleanup, Refresh, theme); die `.status-bar`/`pill`-Icons.
  - **Problem:** Pure Deko-SVGs werden als (leerer) Content gelesen.
  - **Fix:** `aria-hidden="true"` auf **alle** dekorativen SVGs. Gern zentral: da alle diese Icons
    inline stehen, einzeln ergänzen (oder eine Common-Klasse + CSS geht nicht für ARIA — also per
    Attribut). Hinweis: SVGs, die **innerhalb eines beschrifteten Buttons** sitzen (Button hat Text/
    aria-label), sind die häufigsten; die Logo-/Nav-Icons sind die wichtigsten.

### P1 — sollte

- [x] **Range-Slider verlieren den Focus** — *Focus: `outline:none` needs replacement*
  - **Anker:** `input[type="range"] { … outline: none; }` (CSS).
  - **Fix:** `input[type="range"]:focus-visible` mit sichtbarem Ring (z.B. `box-shadow: 0 0 0 3px
    var(--accent-soft)`) ergänzen — analog zu den Text-Inputs (die einen `box-shadow`-Ring haben).

- [x] **`#immich_url` ist `type="text"` statt `type="url"`** — *Forms: correct input type*
  - **Anker:** `<input type="text" id="immich_url" …>`.
  - **Fix:** `type="url"` (wie `#ha_url` / `#comfyui_direct_url` bereits).

- [x] **Speichern: Fehler als Toast, nicht inline; kein Focus auf erstes Fehler-Feld** — *Forms: errors inline, focus first error*
  - **Anker:** `submitForm` / `handleSubmit` (`.catch` → `showNotification('Error saving…')`).
  - **Fix:** einen inline-Fehlerbereich (z.B. `aria-live="assertive"`) am Formular ergänzen und bei
    Fehler das erste betroffene Feld fokussieren; Toast kann bleiben, aber nicht allein.

- [x] **Save-Button wird während des POSTs nicht deaktiviert (Doppel-Submit)** — *Forms: submit stays enabled until request starts, spinner during*
  - **Anker:** `submitForm(form)` (im Unterschied zu `prepareNewPhoto`, das `disabled`+Spinner macht).
  - **Fix:** beim Start des `fetch` Save-Buttons `disabled` + Spinner; nach Completion wieder enable.

- [x] **Dark Mode: kein `color-scheme`, kein `<meta theme-color>`** — *Dark Mode & Theming*
  - **Anker:** `:root`/`body[data-theme="dark"]` CSS-Blöcke; `<head>` (fehlt komplett).
  - **Fix:** `color-scheme: dark` (bzw. `light`) abhängig von `data-theme` setzen (korrigiert
    Scrollbars, native Spinners, `<select>`-Dropdown); `<meta name="theme-color">` auf den
    aktuellen `--surface-0` setzen (bei Theme-Wechsel per JS aktualisieren).

- [x] **`pulse` (Health-Dot) / `fadeIn` nicht unter `prefers-reduced-motion` gestoppt** — *Animation: honor reduced motion*
  - **Anker:** `.health-dot { animation: pulse 2s infinite; }` + `@keyframes pulse`; `.view.active { animation: fadeIn }`.
  - **Fix:** `@media (prefers-reduced-motion: reduce) { .health-dot, .view.active, … { animation: none; } }`
    ergänzen (JS-Lightbox prüft reduced-motion schon; die CSS-Animationen nicht).

- [x] **Sidebar-Tabs ohne URL-Sync (kein Deep-Link)** — *Navigation & State: deep-link stateful UI*
  - **Anker:** `switchTab(tab)` + die 5 `.nav-item`-Buttons.
  - **Fix:** aktiven Tab in `?tab=` (oder `location.hash`) spiegeln und bei Load wiederherstellen
    (`history.replaceState`, damit kein Eintrag pro Klick).

- [x] **„Cleanup Old Previews" ist destruktiv ohne Bestätigung** — *Navigation & State: destructive needs confirmation/undo*
  - **Anker:** `cleanupPreviews()` (Button „Cleanup Old Previews" auf dem Dashboard).
  - **Fix:** Bestätigungs-Modal (wie `confirmModal` bei Reset) **oder** Undo-Toast nach dem Löschen.
    (Kalibrierungs-„Reset" ist dagegen unkritisch — kann ohne Modal bleiben.)

### P2 — nice-to-have

- [x] **`#lightboxImg` / `#cornerImg` ohne explizite `width`/`height` (CLS)** — *Images: explicit dimensions*
  - **Anker:** `<img id="lightboxImg">`, `<img id="cornerImg">`.
  - **Fix:** beim Laden `width`/`height` auf `naturalWidth/Height` setzen (oder ein
    `aspect-ratio`-Sizing), um Layout-Shift zu vermeiden.

- [x] **`...` statt `…`** — *Typography*
  - **Anker (JS-Strings):** `'Preparing...'`, `'Fetching/generating new photo...'` (`prepareNewPhoto`),
    `'Loading previews...'` (`loadGallery`).
  - **Fix:** auf `…` stellen (andere Stellen nutzen es bereits korrekt).

- [x] **Inputs ohne `autocomplete="off"`** — *Forms: avoid password-manager triggers*
  - **Anker:** alle `<input>` im `settingsForm` (insb. `url`/`text`).
  - **Fix:** `autocomplete="off"` auf die nicht-auth Felder.

- [x] **`touch-action: manipulation` / `overscroll-behavior: contain` fehlen** — *Touch & Interaction*
  - **Anker:** global (`html`/`body`) und `.modal-overlay`/`#lightbox`.
  - **Fix:** `button, a { touch-action: manipulation; }`; Modals/Lightbox `overscroll-behavior: contain;`.

- [x] **Große Liste (Gallery) nicht virtualisiert** — *Performance*
  - **Anker:** `loadGallery()` rendert bis `gallery_max_count`(≤500)×3 `<img>` per `.map`.
  - **Fix:** erst bei hohem Cap relevant; optional `content-visibility:auto` auf `.gallery-item`
    oder eine Pagination.

---

## 4. Nicht-Befunde (bewusst NICHT „fixen")

Damit niemand nachfolgend etwas kaputt macht, das bereits korrekt ist:

- **Viewport-Meta** ist ok: `width=device-width, initial-scale=1.0` — **kein** `user-scalable=no` /
  `maximum-scale=1` (kein Anti-Pattern).
- **Kein** `transition: all`, **keine** `onPaste`+`preventDefault`.
- **Text-Inputs** haben `outline:none` **mit** `box-shadow`-Ring → das ist ein gültiger
  Fokuserersatz (nur der **Range**-Slider fehlt, siehe P1).
- **`<select>`** hat explizite `background`/`color` (Windows-Dark-Mode ok) — nur `color-scheme`
  fehlt (P1).
- **Labels** sind durchgehend `for=`/wrapping (klickbar) — korrekt.
- **Placeholders** sind echte Beispielwerte (`http://immich.example.com:2283`, `eink`, …) — der
  „`…`-am-Ende"-Regel geht das nicht im Weg; nicht ändern.
- **Lightbox** behandelt `prefers-reduced-motion` schon in JS (`lightboxReducedMotion()`).
- **Klick-Zoom** auf Vorschau/Galerie ist per `<a href>` + `preventDefault()` gebaut (No-JS-Fallback
  bleibt) — korrekt, nicht „in ein div" umschreiben.

---

## 5. Definition of Done (für die umsetzenden Agenten)

1. Alle **P0**-Befunde umgesetzt **und** abgehakt (Ecken-Keyboard-Pfad, 1× `#notification` +
   `aria-live`, Labels für `#cornerPhotoSelect`/`#calibration_photos`, `aria-hidden` auf Deko-SVGs).
2. Alle **P1** umgesetzt (Focus auf Range, `type="url"`, inline-Fehler+Focus, Save-Deaktivierung,
   `color-scheme`+`theme-color`, reduced-motion, Tab-URL-Sync, Cleanup-Bestätigung).
3. UI-Texte bleiben **Englisch** (AGENTS.md-Konvention).
4. **Neu-Verifikation:** `web-design-guidelines`-Skill auf `templates/settings.html` erneut laufen
   lassen → alle oben gelisteten Punkte sollten nicht mehr auftauchen.
5. **L0** grün: `docker build -f epf-eink-addon/Dockerfile.test -t epf-tests:ui epf-eink-addon` +
   `docker run --rm --entrypoint bash epf-tests:ui -c 'cd /app && python3 -m pytest tests/ -q'`
   (die Suite prüft u.a. die Settings-Seite; `settings.html`-Änderungen dürfen sie nicht brechen).
6. **Release** (falls mit Code-Commit): `config.yaml` `version` bumpen (patch/minor je nach Umfang),
   `CHANGELOG.md`-Eintrag + Doku-Roll-forward im **selben** Commit (AGENTS.md „Version bump is
   mandatory"). UI-only → i.d.R. patch (z.B. 2.12.0 → 2.12.1).

## 6. Offene Punkte / Reihenfolge (Vorschlag)

1. **Zuerst P0** (A11y) — blockiert reale Nutzbarkeit.
2. **Dann P1** — Sichtbarkeit/Robustheit.
3. **P2** optional / bei Gelegenheit.
4. P0+P1 können in **einem** UI-Commit zusammen; danach Skill neu fahren + L0.

**Erledigt:** L0-Testlauf, Version-Bumps (2.12.1, 2.12.3) + CHANGELOG sind durch.
