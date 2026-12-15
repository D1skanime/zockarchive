---
quick_id: 261215-m1t
job_id: 261214-67de
status: complete
date: 2026-12-15
---

# Downloadübersicht sicher leeren

## Umsetzung

- Die frühere Transferjournal-Semantik wurde auf die aktuelle
  `download_orders`-Projektion übertragen: Der neue `dismissed_at`-Zeitpunkt
  blendet nur inaktive Orders aus, erhält sie aber auditierbar in der Datenbank.
- `DELETE /download-transfer-sessions/orders` markiert nur Orders ohne aktive
  Entry-Claims als ausgeblendet. Quelle, Originaldateien, Browserdownloads und
  aktive Übertragungen bleiben unverändert.
- Der Store lädt nach erfolgreicher Ausblendung die serverseitig gefilterte
  Übersicht neu. Ausgeblendete Historie erscheint deshalb nach Reload nicht
  erneut. Ein ausgeblendeter aktiver Altauftrag wird bei einem neuen Start nicht
  wiederverwendet.
- Die Übersicht bietet eine bestätigte, deutsch beschriftete Aktion
  „Downloadliste leeren“; auf Mobilgeräten belegt sie die volle Breite.

## Verifikation

- `npm run typecheck` — grün.
- `npm run build` — grün; nur bekannte CSS-`deep`- und Chunkgrößenwarnungen.
- Python-Kompilierung mit temporärem Bytecode-Pfad — grün.
- Gezielt ausgeführter Trunk-Check — grün.

Keine Testsuite, Browser-Harness oder separate Testumgebung wurde gestartet.
Die verbindliche Projektregel überlässt die Browserbedienung Root; die bestehende
Stale-Manifest-Aktion bleibt unverändert.
