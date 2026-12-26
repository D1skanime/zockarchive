---
quick_id: 261226-jna
status: complete
---

# Quick task: Medienattribution auf erzeugte Scan-ROMs übertragen

## Befund

Der Review-Befund ist bestätigt: Die Anbieterattribution liegt am ursprünglichen
Scan-ROM, während die Medienveröffentlichung das später aus `rom_attrs`
erzeugte ROM verwendet. Dadurch kann der Ergebnis-Checkpoint keine
`media_publication`-Fakten den gewählten Anbietern zuordnen.

## Umsetzung

1. Eine kleine zentrale Übertragungsfunktion für die sichere,
   scan-transiente Entscheidungsattribution bereitstellen.
2. Sie beim Aufbau identifizierter und nicht-identifizierter Ergebnis-ROMs
   anwenden, bevor deren weitere Scan- bzw. Medienverarbeitung beginnt.

## Prüfung

- Gezielte Python-Kompilierung der geänderten Backend-Module und Scoped Trunk.
- Keine Tests oder Testsuiten vor der Live-Abnahme.
