---
quick_id: 261201-lcv
title: Regressionstest-Seams nach ROM- und Scan-Refactor aktualisieren
status: complete
created: 2026-12-01
---

# Regressionstest-Seams nach ROM- und Scan-Refactor aktualisieren

## Befund

Der Volltest meldet sieben neue Frontend-Fehler und einen Backend-Fehler. Die
Scan-Zeilen verwenden nach der übernommenen Cover-Auflösung `useUISettings`,
das einen aktiven Pinia-Kontext erwartet; die isolierten Komponententests
erzeugen ihn bisher nicht. Der Backend-Vertragstest liest nach der
Schema-Aufteilung noch die Kompatibilitäts-Fassade `responses/rom.py`, obwohl
`DetailedRomSchema` und seine Felder fachlich in `rom_detail.py` liegen.

## Umsetzung

1. Die beiden betroffenen Scan-Testdateien mit derselben Pinia-Initialisierung
   wie bestehende Vue-Komponententests versehen. Assertions und Produktcode
   bleiben unverändert.
2. Den Backend-Vertragstest auf das verantwortliche Detail-Schema ausrichten
   und zusätzlich den Re-Export aus der Kompatibilitäts-Fassade prüfen.
3. Nur die betroffenen Frontend- und Backend-Testdateien sowie format-/Typprüfungen
   für die geänderten Testdateien ausführen und die Ergebnisse dokumentieren.

## Akzeptanzkriterien

- Die sieben genannten Frontend-Tests können mit aktivem Pinia die tatsächlichen
  Scan-Zeilenverträge ausführen.
- Der Test beweist weiterhin sowohl die eager geladene Owned-Media-Beziehung als
  auch Felder und den öffentlichen `DetailedRomSchema`-Import.
- Es gibt keine Änderung an Produktionsdateien und keine abgeschwächte Assertion.

## Ergebnis

Die Scan-Komponententests richten nun ihren Pinia- und WebP-Testkontext am
Produktvertrag aus. Der ROM-Vertragstest folgt dem verantwortlichen
Detail-Schema und stellt zusätzlich sicher, dass der alte öffentliche Import
über die Fassade erhalten bleibt. Architektur-Dokumentation ist nicht
betroffen, weil weder Produktionsverantwortungen noch Laufzeitgrenzen geändert
wurden.
