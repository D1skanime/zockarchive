# Quick 261203-ml7 – HIGH-Reviewkorrekturen

## Umsetzung

- Eine konfliktfreie, bestätigte PS3-Title-ID wird nun über den vorhandenen
  ScreenScraper-Adapter als reiner `serialnum`-Schritt vor Hash- und
  Namensabfragen versucht. Ein Treffer beendet den Ablauf; ein Miss fällt
  einmalig in Hash- und vorhandene Namensuche zurück, ohne die Serial-Abfrage
  zu wiederholen. Widersprüchliche Evidenz bleibt auf dem kontrollierten,
  nicht-exakten Pfad.
- Kleine bestehende PS3-Ordnerquellen mit bekannter Größe können über die
  vorhandene, mapping-gebundene Manifest-POST vorbereitet werden. Die Antwort
  behauptet dabei keine Dateianzahl (`preparable`, `member_count=0`). Erst die
  verifizierte Inventur entscheidet zentral über mindestens 4 GB oder mehr als
  20 Mitglieder. Kleine Einzeldateien und die bisherigen Regeln anderer
  Plattformen bleiben unverändert.
- Die Architektur-Dokumentation beschreibt die gezielte PS3-Vorbereitung und
  ihre Evidenzgrenze.

## Verifikation

- Der disposable, gezielte Backendlauf für die zwei neuen PS3-Tests sowie die
  direkt betroffenen Folder- und Scan-Tests: 53 bestanden.
- Fokussiertes `trunk check`: grün.
- Ein direkter mypy-Aufruf meldet ausschließlich bereits bestehende Fehler in
  `backend/utils/database.py`; keine Meldung stammt aus den geänderten Dateien.
- Keine externen Provider, Produktionsdaten oder Browser-UAT wurden verwendet.
  Die projektspezifische Browserregel reserviert die Bedienprüfung weiterhin
  für die menschliche Dev-Umgebung.

## Übergabe

Die zwei HIGH-Befunde sind auf dem Auftragsbranch korrigiert. Eine Annahme,
ein Main-Merge, ein Release oder ein behaupteter Prod-UAT-Erfolg ist nicht
ausgeführt.
