# Plan: Settings-Kanaltrennung — HA-Optionen nur noch für Anbindung (v2.8.0)

> **Status:** ✅ DONE — implementiert 2026-11-28, **L0: 349 passed, 12 skipped (8 live + 4 Docker-Integration) in 32.6 s**, 4 neue Fälle in `tests/test_options_channel.py` grün, ASPICE-Dokumente re-baselined (EPF-REQ-001 Rev. 2.8.0, EPF-TST-001 Rev. 2.8.0, EPF-RPT-001 §6.12).
> **Auftrag (Nutzer, 2026-11-28):** „Aktuell haben wir zwei Stufen — direkt in HA in der
> Configuration der App, und dann im Webinterface unserer App. Überlege Dir, ob das so sinnvoll
> ist oder ob wir bsw. die Settings rein nach HA verlagern sollten (dort sind sie persistent und
> übersteuern aktuell sowieso die Settings in der App)." — nach Analyse: **nicht** in HA verlagern,
> sondern die Kanäle an einer sauberen Grenze trennen (Variante C, vom Nutzer abgenickt: „Ja, so
> machen wir es").

---

## 1. Kontext & Ist-Zustand (verifiziert gegen Code)

**Fakten, die die Entscheidung tragen:**

1. **Die HA-Optionen übersteuern heute *nichts*.** Der Config-Watcher legt
   `config/config.yaml` nur an, wenn sie nicht existiert (Seed aus Env); existiert sie, ist sie die
   *einzige* Laufzeit-Quelle (`update_app_config()` liest nur aus der YAML). Eine
   Options-Änderung in HA + Neustart wirkt nach dem ersten Start daher **nicht** — genau das, was
   sich für den Nutzer nach „zwei konkurrierenden Stufen“ anfühlt.
2. **„In HA persistent“ ist kein Argument:** die Runtime-YAML liegt auf demselben Add-on-Data-Volume
   (`/data/epf-eink-addon/…`) und übersteht Neustart *und* Upgrades genau wie `options.json`.
3. **Nicht verlagern nach HA**, weil: (a) HA-Optionen greifen erst **nach Add-on-Neustart**
   (bashio liest beim Start) — der Hot-Reload über den Watchdog wäre weg; (b) das reiche UI
   (Workflow-Slots mit API-JSON-Validierung, Preview-Galerie, Status-Cards, Lightbox) ist im
   flachen HA-Schema-Editor nicht abbildbar — ein Workflow-JSON in ein `str`-Feld zu kleben ist
   kein Settings-Erlebnis.

**Entscheidung (Variante C):** *Kanäle an einer sauberen Grenze trennen.*
**Regel: „Wie verbinde ich“ → HA-Optionen. „Was zeige ich wie“ → Einstellungsseite (einziges
Bearbeitungskanal für Display/Verhalten).**

## 2. Design-Entscheidungen

| # | Entscheidung | Begründung |
|---|--------------|------------|
| D1 | **17 Display-/Verhaltungs-Optionen aus `options:`/`schema:` streichen:** `rotation_angle`, `color_enhance`, `contrast`, `dithering_strength`, `display_mode`, `image_order`, `dithering_method`, `date_overlay`, `frame_orientation`, `frame_flipped`, `gallery_max_count`, `gallery_retention_days`, `wakeup_interval`, `sleep_start_hour`, `sleep_start_minute`, `sleep_end_hour`, `sleep_end_minute` | Sie sind reine Präsntations-/Verhaltenseinstellungen; die Einstellungsseite besitzt sie bereits (Kanal-Badge `runtime YAML`), inkl. Hot-Reload, Validierung, Reset-to-defaults. In den HA-Optionen waren sie nach dem ersten Start totes Gewicht |
| D2 | **19 Optionen behalten** (Anbindung/Secrets/Quelle/Log): `image_source`, `immich_api_key`, `immich_url`, `album_name`, `ha_api_token`, `ha_url`, `comfyui_prompt`, `comfyui_negative_prompt`, `comfyui_width`, `comfyui_height`, `comfyui_seed`, `comfyui_max_generations`, `comfyui_entity_id`, `comfyui_direct_url`, `comfyui_workflow_json`, `comfyui_checkpoint`, `comfyui_workflows`, `comfyui_active_workflow` (beide nur als Seed der Slot-Liste), `log_level` | Alles, was der Add-on zum *Starten/Verbinden* braucht. `album_name` = Anbindungsziel (welches Album wird gezogen); die ComfyUI-Parameter sind Seeds des Built-in-Workflows / der Slot-Liste für ComfyUI-only-Setups ohne Web-UI-Edit |
| D3 | **`run.sh` und `app.py` bleiben unberührt** (Env-Reads + `bashio::config`-Exports der 17 bleiben) | `bashio::config` liest `options.json` *unabhängig vom Schema*. Altfelder in `options.json` (manuell gesetzt oder von älteren Versionen gespeichert) seeden damit weiterhin den ersten Start — **Migration gratis**: laufende Instanzen sind unangetastet (YAML existiert ja schon), neue Instanzen konfigurieren Display-Settings einmalig im Web-UI. Kein Code-Pfad ändert Verhalten, nur die *Angebotsoberfläche* im HA-Config-UI schrumpft |
| D4 | **Web-UI ist das einzige Bearbeitungskanal für alle 17** (Kanal-Badges in `settings.html` bleiben korrekt: die 17 tragen `runtime YAML`; `HA option`-Badges haben nur die Secrets/Log-Level-Statuszeilen) | UI muss nicht umgebaut werden; die Seite zeigt die 17 bereits als bearbeitbar + Read-only-Echo des Deploy-Kanals (`runtime_status`) |
| D5 | **Versionsbump `2.7.1 → 2.8.0`** (minor: sichtbare Änderung der Config-Oberfläche, kein Feature/Patch) | Repo-Konvention: Version-Bump im selben Commit, sonst zeigt der Store kein Update an |
| D6 | **Guard-Test gegen Rückkehr** („7-colours“-Prinzip): ein Manifest-Test, der (a) die 19 behauptet, (b) die 17 als *abwesend* in `options` *und* `schema` prüft, (c) `set(options) == set(schema)` als Manifest-Invariante prüft | Ohne den Test könnte ein zukünftes Feature eine Display-Option „passend“ zurück ins Schema legen und die Kanaltrennung stillschweigend aufheben |

## 3. Umfang (Dateien)

| Datei | Änderung |
|-------|----------|
| `epf-eink-addon/config.yaml` | `version: 2.8.0`; 17 Einträge aus `options:` **und** `schema:` entfernen |
| `epf-eink-addon/run.sh` | **keine** (D3) |
| `epf-eink-addon/app.py` | **keine** (D3) |
| `epf-eink-addon/templates/settings.html` | **keine** (D4) |
| `epf-eink-addon/README.md` | Configuration-Sektion umschreiben: „Add-on options (HA config page)“ = die 19; die Display-Settings-Sektionen (Frame & Rotation, Color, Gallery, Power) werden als **settings-page-only** (runtime YAML) beschrieben, nicht mehr als Optionen; „Two channels“-Notiz bleibt (Options = Seed) |
| `README.md` (Root) | Config-Schritt 2 + Web-UI-Absatz auf die getrennten Kanäle justieren (Anbindung = Optionen, Display = Web-UI) |
| `epf-eink-addon/CHANGELOG.md` | Eintrag `[2.8.0]` |
| `docs/requirements_specification_aspice.md` | neue **FR-037 (Configuration Channel Separation)**; **IFR-004** (Schema-Feldliste) auf die 19 Felder umgeschrieben; Revisions-Hinweis |
| `docs/test_specification_aspice.md` | **TC-IFR-004** neu (19 Felder); neue **TC-FR-037** mit automatisierten Fällen; Revisions-Hinweis |
| `epf-eink-addon/tests/test_options_channel.py` | **neu**: Manifest-Guard (D6) |
| `docs/test_report_aspice.md` | nach Lauf: Kontingent + Verdict-Zeile neu gezählt (Release-Gate-Konvention) |

Nicht betroffen: `conftest.py` (injected Env-Vars bleiben gültig — `app.py` liest sie wie zuvor),
`test_gallery_history.py` (prüft nur `DEFAULT_CONFIG`-Defaultwerte, kein Manifest-Read), L1-Teste
(nur echte Backends, keine Manifest-Prüfung), `cpy.pyx`.

## 4. Requirements (Zusammenfassung; vollständig in EPF-REQ-001 Rev. 2.8.0)

- **FR-037 (Configuration Channel Separation):** Das Manifest SHALL nur
  Anbindungs-/Secrets-/Quellen-Optionen + `log_level` definieren (die 19 Felder, D2).
  Display-/Verhaltungs-Einstellungen (die 17, D1) SHALL *nicht* im Manifest vorkommen; sie sind
  Eigentum der Einstellungsseite / des Runtime-YAML. Das Entfernen aus dem Schema ändert **keinen**
  Env-/Seed-Pfad: ein in `options.json` vorliegendes Legacy-Feld (manuell gesetzt) wird weiterhin
  beim ersten Start ge-seedet (Backward-Kompatibilität). Invariante: `set(options) == set(schema)`.
- **IFR-004 (neu gefasst):** Schema = genau die 19 Felder mit unveränderten Typen/Rängen.

## 5. Testfälle (Zusammenfassung; vollständig in EPF-TST-001 Rev. 2.8.0)

- **TC-IFR-004 (neu):** Manifest-Inspektion — die 19 Felder mit Typ/Rang; die 17 **nicht** in
  `options`/`schema`.
- **TC-FR-037 (neu, automatisiert in `tests/test_options_channel.py`):**
  1. `test_kept_options_present_and_typed` — alle 19 in `options` *und* `schema`, erwartete Typen
     (list/str/int/float).
  2. `test_display_options_absent_from_manifest` — die 17 sind weder in `options` noch in `schema`
     (Rückführungs-Prävention).
  3. `test_options_keys_equal_schema_keys` — die Key-Sets sind identisch (Manifest-Invariante).
  4. `test_seed_path_survives_removed_schema` — Env `ROTATION_ANGLE`/`FRAME_ORIENTATION`/
     `SLEEP_START_HOUR`/`GALLERY_MAX_COUNT` (nicht mehr im Schema) werden bei frischem Import
     weiterhin in `DEFAULT_CONFIG` ge-seedet → Legacy-Optionen in `options.json` behalten ihre
     Seed-Wirkung (D3).
- **Bestand:** die volle L0-Suite muss unverändert grün bleiben (keine Code-Pfade geändert) —
  insbesondere `test_gallery_history.py` (Defaultwerte) und alle `settings.html`-Round-Trips, die
  die 17 per *Form* setzen (Form-Feldnamen ≠ Manifest-Optionen seit 2.3.2).

## 6. Risiken / Verifikation

| Risiko | Gegenmaßnahme |
|--------|---------------|
| Nutzer erwartet weiterhin, `rotation_angle` o. ä. im HA-Config-UI zu finden | README beider Ebenen beschreibt, wo die Einstellung jetzt lebt (Einstellungsseite); `CHANGELOG`-Eintrag nennt den Umzug explizit |
| Altes `options.json`-Feld wird „vergessen“ und stört | D3: es seedet weiter; es wird einfach nicht mehr im UI angezeigt. Kein Datenverlust |
| Zukünftiges Feature legt eine Display-Option „passend“ zurück ins Schema | TC-FR-037 Fall 2 (praktisch) + D6-Guard-Test (automatisiert) |
| Schema-Änderung bricht HA-Config-UI | Supervisor ignoriert unbekannte gespeicherte Keys; `options:`/`schema:` bleiben paarweise konsistent (Test Fall 3) |

**Verifikation (vor Implementierung, erledigt):** alle 17 Namen über Repo gephant (siehe
`grep`-Protokoll im Commit-PR): Auftaucht nur in `config.yaml` (Manifest), `run.sh` (Export —
bleibt), `app.py` (Env-Reads — bleiben), `README.md` (beide), `settings.html` (nur Form-Feldnamen +
Badges, keine Schema-Referenz), `conftest.py` (Env-Inject — bleibt), `docs/*` (ASPICE — oben
gepflegt), `CHANGELOG.md` (historisch, nicht anfassen). **Keine** weitere Datei referenziert die 17
als *Manifest-Optionen* — Plan ist konsistent, umsetzbar ohne Code-Änderungen in `app.py`/`run.sh`.
