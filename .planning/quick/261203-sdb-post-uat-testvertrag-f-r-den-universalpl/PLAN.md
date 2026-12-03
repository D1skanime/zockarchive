---
quick_id: 261203-sdb
job_id: 261203-eb68
phase: 57
status: complete
---

# Post-UAT-Testvertrag für UniversalPlatformSlug

## Bereits abgedeckte UAT-Verträge

Direkte Tests der Phase decken SFO-Normalisierung und -Konflikte, exakte
ScreenScraper-Serial-Reihenfolge und Fallback, Dreamcast-Disc-Gruppierung,
Dateiauswahl sowie die Download-Inventurgrenzen 19/20/21 ab. Die FilesTab-Story
dokumentiert Einzeldatei- und Mehrdisc-Zustände.

## Ergänzung

Den öffentlichen `base_handler`-Reexport direkt prüfen: die zur abgenommenen
PS3- und Windows-Scannerlogik verwendeten `PS3`- und `WIN`-Member müssen zur
Laufzeit als vollständige Universal-Enum verfügbar bleiben. Kein Produktcode,
keine UI-Simulation und kein Snapshot werden geändert.

## Verifikation

Nur die geänderte Testdatei gezielt ausführen und danach ihren formalen Check
ausführen. Keine vollständige Suite.
