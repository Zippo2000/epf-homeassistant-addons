# Dashboard Status-Anzeige – Header-Pills als einzige Quelle (2.7.0)

**Status:** implementiert · **Version:** 2.7.0 · **Date:** 2026-11-28

## Ausgangslage

Im Dashboard-Bereich (View „Overview") befanden sich **zwei parallele Darstellungen**
derselben drei Statusdaten:

| Element | IDs | Zustand vor 2.7.0 |
|---|---|---|
| **Header-Pills** (Status-Strip, immer sichtbar) | `healthText`, `batteryPercentageHeader`, `deliveredAtTime` | ✅ wurden korrekt live aktualisiert |
| **View-Karten** (Dashboard, `status-grid`) | `healthText2`, `batteryPercentage`, `photoStatus` + Details | ❌ statische Platzhalter (`Checking…`, `-- %`, `No data received`) |

Die View-Karten wurden beim UI-Redesign eingefügt; die JS-Polling-Funktionen
(`checkHealth`, `updateBatteryInfo`, `updatePhotoStatus`) wurden aber nie auf die
neuen IDs erweitert. Ergebnis: doppelte, teilweise falsche Darstellung.

## Entscheidung (2.7.0)

Die drei View-Karten werden **komplett entfernt**. Health, Battery und Photo-Status
werden **ausschließlich über die Header-Pills** angezeigt, die bereits korrekt
aktualisiert wurden. Die ComfyUI-Generation-Karte (`generationInfo`) bleibt in der
Dashboard-View (sie hat kein Äquivalent in der Header-Leiste).

## Änderungen

| File | Änderung |
|---|---|
| `templates/settings.html` | Drei View-Karten aus der `status-grid` entfernt; nur `generationInfo` bleibt |
| `templates/settings.html` | JS: keine View-ID-Referenzen (Header-Pills-Logik unverändert) |
| `tests/test_ui_visual.py` | `TestDashboardStatusCards` angepasst (nur ComfyUI-Karte + „keine entfernten IDs"-Guard) |
| `tests/test_docker_integration.py` | View-ID-Tests → `test_view_card_ids_absent_from_html` |
| `tests/test_functional.py` | `test_battery_file_written_after_download` + `test_battery_state_survives_restart` (Persistenz, FR-018) |
| `app.py` | Batterie-Persistenz: `battery.json` in `photo_dir` (`_load_battery_state` / `_save_battery_state`) |

## Offene Punkte

- (none – vollständig implementiert und getestet)
