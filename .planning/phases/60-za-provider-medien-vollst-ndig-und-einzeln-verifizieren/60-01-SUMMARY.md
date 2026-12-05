# Plan 60-01 Summary: Libretro Title Screens

Status: ausgeführt.

`475351f25` persistiert die von Libretro bei aktivem `TITLE_SCREEN` gelieferten
Named Titles als `libretro_metadata.title_screen_url/path`. Die Veröffentlichung
läuft über den vorhandenen write-fenced `ScanMediaBatch` und
`store_media_file`-Pfad; Titel bleiben damit außerhalb der Owned-Media-Rollen.
Die vorhandenen Anzeige- und Export-Fallbacks lesen den Pfad nach
ScreenScraper und ES-DE. Named Snaps bleiben Screenshots, Named Logos bleiben
Logo-Kandidaten und werden beim allgemeinen Metadaten-Merge nicht in ein
falsches Feld übernommen.

Eine additive, rückwärtskompatible Alembic-Migration `0156` ergänzt die
JSON-Spalte. `44c8da531` unterscheidet einen deaktivierten oder fehlgeschlagenen
Named-Title-Abruf von einer bestätigten Leerantwort: Nur Letztere entfernt die
vorherige Libretro-Title-Screen-Metadatum atomar über den bestehenden
`ScanMediaBatch` und dessen Cleanup-Intent; alle anderen Fälle bewahren den
Update-Fallback.

Nachweis: `trunk fmt`, `trunk check`, temporär isolierter Python-Bytecode-
Syntaxlauf sowie Frontend-Typecheck und -Build sind grün. Der direkte Pytest
lief nicht gegen eine Datenbank: die vorhandene `Phase34 target guard` hat ihn
vor dem Import wegen fehlender tokenisierter Testumgebung erwartungsgemäß
abgewiesen. Der vorhandene Runner wurde nicht benutzt, weil er Compose-Config
in Evidenzdateien schreibt und dies für diesen Auftrag untersagt ist.
