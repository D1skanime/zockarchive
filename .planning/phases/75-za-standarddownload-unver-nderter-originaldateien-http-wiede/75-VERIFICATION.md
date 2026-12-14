# Phase 75 technische Verifikation

**Stand:** Vor Root-UAT, 14.12.2026

Diese Verifikation belegt nur statische und lokale technische Bereitschaft. Sie
ersetzt keine Browser-UAT und behauptet keinen lokalen Downloadabschluss.

## Umgebung und Isolation

| Gegenstand | Ergebnis |
| --- | --- |
| Arbeitsbranch | `ki/za-261214-67de` |
| Vorgänger | `ki/za-261214-59ea` bei `22b603e113336c69070721505fafbca906ddfe85` nur als unangenommene Wiederverwendungsgrundlage untersucht |
| UAT-Compose-Projekt | `za75-download-261214-67de`, getrennt von `pgdp` und Team4s |
| Quelle | synthetische TXT/NFO, ausdrücklich synthetische Archiv-ähnliche Teile, mehrere Originale, kleine ISO und Sparse-Range-Datei, read-only eingehängt |
| Katalogeinrichtung | Root führt normalen Setup- und Scan-Ablauf aus, keine Datenbank-Direktseeds |
| Externe Dienste/NAS | nicht verwendet |

Vor Wiederverwendung wurde `phase74_download_uat_fixture.py` des unangenommenen
Vorgängerbranches nur lesend inventarisiert. Seine UAT-Behauptungen wurden nicht
übernommen. Bestehende permanente Compose-Projekte wurden nicht angehalten,
zurückgesetzt oder verändert.

## Ausgeführte Nachweise

| Nachweis | Ergebnis |
| --- | --- |
| `PYTHONPYCACHEPREFIX=<TMP> uv run python -m compileall -q handler/metadata tools/phase75_standard_download_uat_fixture.py` | bestanden |
| `trunk check backend/handler/metadata/__init__.py backend/handler/metadata/gamelist_handler.py backend/tools/phase75_standard_download_uat_fixture.py backend/docker-compose.pc-integration-test.yml` | bestanden |
| Isolierter Stack-Heartbeat | bestanden, HTTP 200 |
| `git diff --check` | bestanden |
| `npm run typecheck` | nicht bestanden, ausschließlich bekannte Drift in `src/stores/scanning.ts`, `useBrowserDownloadQueue/index.test.ts` und `useScanLifecycle/index.test.ts`; vor UAT nicht verändert |
| `npm run build` | bestanden, mit vorhandenen CSS-`deep`-, Chunk-Größen- und Abhängigkeits-`eval`-Warnungen |
| gesamtes `trunk check` | nicht ausführbar wegen internem Trunk-Fehler `f6b78eb4c2644a54a8036266c9f8bcf5` |
| fokussiertes `trunk check` aller geänderten Runtime-, Compose- und Operationsdateien | bestanden |
| vollständige oder gezielte Testsuiten | nicht ausgeführt, vor UAT verboten |
| Browser, Screenshots, Browserinstallation | nicht ausgeführt, vor UAT verboten |

## Ausführungsbefund

Der erste App-Start des isolierten Stacks meldete einen zirkulären Import bei
der Reload-Prozessinitialisierung: Dateisysteminitialisierung importierte die
Metadata-Paketregistrierung, während Provider wiederum Dateisystemhandler
importierten. Als unmittelbar blockierender UAT-Fehler wurde die Registry lazy
gemacht und der Gamelist-Dateisystemzugriff auf späte Auflösung umgestellt. Der
zweite isolierte Start antwortet am Heartbeat mit HTTP 200. Das ist ein
Startbereitschaftsnachweis, kein Download- oder Browserergebnis.

## Nicht behauptete Ergebnisse

- Kein Firefox- oder Chromium-Download, keine Browser-Wiederaufnahme und keine
  Mehrfachdownloadberechtigung wurden durch den Agenten geprüft.
- Kein lokal gespeicherter oder verifizierter Browserdownload wird behauptet.
- Kein Netzunterbruch, Reload, Tab-Schließen, Browserneustart, Re-Login,
  Rechtewechsel, Source-Stale-Fall oder kontrollierter Absturz wurde geprüft.
- Die Sparse-Datei ist kein 120-GB-Übertragungsnachweis. Ihre SHA-256 wird
  bewusst nicht vorab vollständig berechnet.

## Root-Übergabe

Die notwendigen Ressourcen stehen in der joblokalen Datei `$TMPDIR/ki-uat-keep.txt`:
ein Compose-Projekt und dessen Fixture-Pfad. Adresse und Port stehen nur in
`75-UAT.md`. Nach Root-Freigabe oder Abbruch werden diese temporären Ressourcen
regelkonform entfernt.
