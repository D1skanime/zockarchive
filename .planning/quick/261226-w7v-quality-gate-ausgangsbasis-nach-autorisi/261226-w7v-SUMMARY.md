---
id: 261226-w7v
status: blocked
---

# Schnellaufgabe: Quality-Gate-Ausgangsbasis nach Main-Fortschritt

## Analyse

Der Gate-Lauf 3 vergleicht weiterhin den bei Auftragsbeginn gespeicherten
`main_sha` `c656145524…` mit dem aktuellen `main` `11482bbefa…`. Der aktuelle
Main-Commit ist korrekt als Vorfahr des Arbeitsbranches enthalten. Die
Integrationsanweisung wurde also umgesetzt, ohne `main` selbst zu verändern.

Die vorherige Änderung von `job.json` war nicht dauerhaft: Der Runner stellt
bei der nächsten Job-Synchronisierung die zentrale Auftragsbasis wieder her.
Eine im Branch commitbare Änderung kann diese externe, unveränderliche
Ausgangsbasis deshalb nicht korrigieren.

## Umsetzung

Keine Produkt- oder Teständerung vorgenommen. Ein Zurücksetzen oder
Verschieben von `main` auf `c656145…` würde die ausdrückliche Anweisung
verletzen, den integrierten Schnellscan-Stand zu erhalten, und wurde nicht
ausgeführt.

## Erforderliche zentrale Korrektur

Der ki-run-Auftrag `261226-da48` braucht außerhalb des Branches eine
autorisierte Aktualisierung seiner erwarteten `main_sha` auf
`11482bbefa429ceeaf54955126888f1e1186c53e` oder eine gleichwertige Gate-Ausnahme
für den dokumentierten Merge `1d585db7a…`. Danach kann die Regel die
unveränderte Main-Referenz korrekt prüfen.

## Nachweis

- Gate-Runde 3: derselbe blockierende Befund, alle anderen blockierenden
  Checks grün.
- `git merge-base --is-ancestor main HEAD`: erfolgreich.
- Keine Tests, Testsuiten oder Browserprüfungen gestartet und keine Tests
  abgeschwächt.
