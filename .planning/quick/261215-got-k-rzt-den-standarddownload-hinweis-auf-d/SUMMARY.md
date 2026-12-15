---
quick_id: 261215-got
job_id: 261214-67de
status: complete
---

# Standarddownload-Hinweis verkürzen: Summary

Der Hinweis für Standarddownloads lautet im Deutschen nun exakt:
"Pause und Fortsetzen über die Downloadliste Ihres Browsers." Die gleichnamige
Übersetzung wurde in allen 18 Sprachdateien entsprechend gekürzt. Sie enthält
keine dauerhafte Warnung zur lokalen Prüfsummenprüfung mehr. Die ehrlichen
Queue-Zustände und die native Downloadlogik wurden nicht verändert.

## Nachweise

- Der Mensch bestätigte zuvor auf normalem Dev den vollständigen nativen
  Standardpfad für die einzelne NFO- und ISO-Datei, jeweils mit gleicher Größe
  und SHA256 wie die physische Dev-Quelle. Dieser Nachweis bleibt erhalten;
  er wurde nicht durch einen Altpfad ersetzt oder erneut gefahren.
- Lokalisierungs-Vollständigkeit und Sortierung, Frontend-Typecheck,
  Produktionsbuild, gezielter Trunk-Check und Whitespace-Prüfung bestanden.
  Die unveränderten Build-Warnungen zu bestehenden :deep-Regeln, großen
  Chunks und einer Drittanbieter-eval-Stelle bleiben bekannt.
- Der laufende reguläre Windows-Schnellscan wurde nur lesend beobachtet und
  schloss erfolgreich ab. Diablo IV wurde mit Diablo IV.iso und Diablo IV.nfo
  inventarisiert. Einzelne Meldungen zu veränderten Medienkatalogen betreffen
  Provider-Medien, nicht die Diablo-Dateien. Kein Scan-Neustart, Reset,
  SQL-Eingriff oder Quellzugriff erfolgte.

## Offen für Root-UAT

Der Dateien-Reiter-NFO-Abgleich bleibt als Root-Browserprüfung offen. Der Scan
ist bereits abgeschlossen und darf nicht erneut gestartet werden. Browser-
Abbruch und -Fortsetzung sowie ein 120-GB-Nachweis sind weiterhin nicht geprüft.
