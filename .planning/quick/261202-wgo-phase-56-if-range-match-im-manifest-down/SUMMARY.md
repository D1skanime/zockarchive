---
quick_id: 261202-wgo
title: Phase-56 If-Range-Match im Manifest-Downloader diagnostizieren
status: complete
completed: 2026-12-02
---

# If-Range-Match im Manifest-Downloader

## Befund und Korrektur

Die ETag- und If-Range-Entscheidung in `manifest_attachment_response` nutzt
denselben persistierten starken ETag. Der konkrete statische Fehler lag
davor: `ArchiveManifestTransferLease.iter_verified_chunks` behandelte einen
normalen Client-Abbruch einer Teilantwort als beliebige Ausnahme und
widerrief dadurch die Archive-Repräsentation. Ein nachfolgender Request mit
dem zuvor ausgegebenen ETag konnte deshalb nicht mehr als gültige 206-Range
fortgesetzt werden.

Abbruch und Cancellation schließen nun weiterhin den Producer und dessen
Limiter-/Descriptor-Ressourcen, widerrufen aber nicht die persistierte
Repräsentation. Echte Lese-, Hash- oder Quellenfehler bleiben im
Fehlerpfad und widerrufen sie weiterhin fail-closed.

Der Harness besitzt zusätzlich `--stop-after-if-range-diagnostic`. Nach
Provisionierung, API-Start und Limiterprüfung erstellt er ein autorisiertes
Manifest und prüft nur eine initiale sowie eine passende If-Range mit je 32
Bytes. Der Receipt enthält ausschließlich Status, Header-Präsenz und
Gleichheitsbooleans.

## Nachweis

- `trunk check backend/handler/filesystem/download_manifest_transfer.py backend/tools/measure_deterministic_zip64_delivery.py` erfolgreich.
- Der frische, transferfreie Harness-Versuch wurde durch die externe
  Sitzungsgrenze vor einem Dienst-Receipt beendet. Er ist ausdrücklich kein
  Protokoll-Erfolg; keine weitere Wiederholung in diesem Quick.
- Keine Testsuite, kein Browser, keine Produktions- oder NAS-Daten.

## Folgeaufruf

`uv run python backend/tools/measure_deterministic_zip64_delivery.py --root <auftrags-eigener-tmp-ordner> --receipt <auftrags-eigener-redigierter-receipt> --stop-after-if-range-diagnostic`

Der anschließende vollständige Harness-Lauf bleibt ein separater Nachweis.
