---
quick_id: 261202-wgo
title: Phase-56 If-Range-Match im Manifest-Downloader diagnostizieren
status: complete
created: 2026-12-02
---

# Phase-56 If-Range-Match im Manifest-Downloader diagnostizieren

## Befund

Ein vollständiger current-code Harness-Lauf erreichte Setup, Provisionierung,
ASGI-Start und Limiter, scheiterte aber später bei
`protocol-range-if-range-match`. Cleanup gelang. Die Ursache darf weder aus
einem historischen Receipt noch aus Browserverhalten abgeleitet werden.

## Plan

1. Einen isolierten, transferfreien Protokollmodus ergänzen, der autorisiert
   ein Manifest erstellt und nur zwei 32-Byte-Range-Anfragen ausführt:
   initial und passendes `If-Range`. Der Receipt enthält nur Status,
   Header-Präsenz und Gleichheitsbooleans, nie ETag, Token, Pfad oder SQL.
2. Den konkreten Status gegen die bestehende ETag/If-Range-Entscheidung im
   Manifest-Downloader abgleichen und ausschließlich diese Pipeline
   korrigieren, falls ein Produktfehler belegt ist. **Ergebnis:** Die
   Headerentscheidung selbst vergleicht korrekt denselben starken ETag. Der
   statische Fehler lag im Lease: ein regulärer Response-Abbruch lief in den
   allgemeinen `BaseException`-Zweig und widerrief damit die Repräsentation
   vor dem nachfolgenden If-Range-Request.
3. Gezielte statische Checks und eine frische transferfreie Wiederholung
   ausführen. Kein vollständiger ZIP-Download, keine Testsuite, kein Browser,
   keine Produktions- oder NAS-Daten. **Ergebnis:** Die gezielte Ausführung
   wurde vor Dienststart durch die Sitzungsgrenze beendet und nicht als
   Nachweis gewertet; der Diagnosemodus bleibt für den folgenden
   sessionbasierten Harness-Lauf verfügbar.
