---
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
status: complete
---

# Katalogprojektion für vorhandene DLC-Komponenten

## Befund

Die bestehende Phantom-Liberty-Komponente besitzt eine zulässige Katalogidentität,
erhält aber weder die aktive Katalogbeschreibung noch Herkunft oder sichtbaren
Linkstatus. ROM-Auflösung allein erfüllt die unabhängige Hauptspiel-/Komponenten-
Verknüpfung nicht.

## Umsetzung

1. Die bestehende Komponentenantwort und ihr Editorziel gegen den vorhandenen
   lokalen Kataloglink abgleichen.
2. Eine schmale, komponentenbezogene Projektion ergänzen, die nur akzeptierte
   Links der aktiven Generation liest und weder Komponenten anlegt noch den
   Hauptspielwert überschreibt.
3. Linkstatus und geschützte Entkopplung an der sichtbaren DLC-Oberfläche
   verfügbar machen, dann gezielte statische und read-only Runtime-Nachweise
   dokumentieren. Root führt Browser-UAT aus.
