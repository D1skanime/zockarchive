---
id: 261211-regression-refactor-private-imports
type: quick
status: complete
---

# Regression: private Refactor-Abhängigkeiten wiederherstellen

## Anlass

Gate 25 belegt echte Laufzeit- und Collection-Fehler aus der ROM-Modulzerlegung:
Unterstrich-Symbole wurden durch Wildcard-Importe nicht übernommen. Weitere
gezielte Regressionen betreffen den semantischen Medien-, Download- und
LaunchBox-Vertrag.

## Umsetzung

1. Alle bestätigten privaten Abhängigkeiten an ihren fachlichen Modulgrenzen
   explizit importieren und notwendige alte Facade-Exports erhalten.
2. Die verbleibenden fehlgeschlagenen Verträge gegen die neue Modularchitektur
   untersuchen und nur bei gleichwertigem Schutz anpassen.
3. Ausschließlich die zuvor fehlgeschlagenen Testdateien und Collection-Fälle
   im isolierten Harness nachprüfen. Bereits grüne Shards werden nicht erneut
   als ganze Shards gestartet.

## Grenzen

Keine Scanner-Lernanbindung, keine UAT-Stack- oder Datenänderung und keine
zusätzlichen Skips oder Testabschwächungen.
