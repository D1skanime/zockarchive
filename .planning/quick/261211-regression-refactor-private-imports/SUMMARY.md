---
id: 261211-regression-refactor-private-imports
type: quick
status: complete
---

# Regression: ROM-Refactor-Abhängigkeiten wiederherstellen

## Ergebnis

Die ROM-Modulzerlegung behält private Hilfen nun an ihren tatsächlichen
Modulgrenzen explizit bei. Der historische Datenbank-Facade exportiert die
weiterhin benötigten Cache-Hilfen kompatibel. Download, Listen, Cache,
Scan-Abgleich und Content-Auslieferung verlieren damit keine Unterstrichnamen
mehr durch Wildcard-Importe.

Der LaunchBox-Medienpfad löst seinen Provider-spezifischen Medientyp zur
Laufzeit im Provider-Modul auf. Die Storage-Inventur verweist auf den neuen
Base-Besitzer des ZIP-Cache-Schreibpfads. Die Architekturtests verfolgen die
eigentlichen Fachmodule, ohne ihren Download-, Medien- oder
Speicherschutzvertrag zu reduzieren.

## Nachweis

- Scoped `trunk fmt` und `trunk check` für alle geänderten Dateien: grün.
- Isolierter Phase-34-Lauf: 23 gezielte Knoten, einschließlich beider zuvor
  fehlerhafter Collections, grün.
- Isolierter Phase-34-Lauf: 26 zuvor rote Knoten; nach der gezielten
  Modulbindungs-Korrektur vier verbleibende Knoten erneut ausgeführt, alle
  vier grün. Damit sind die 31 zuvor roten Backend-Knoten abgedeckt.

## Grenzen

Es wurde keine vollständige Regression gestartet. Bereits grüne Shards und die
noch nicht vom Supervisor ausgeführten Shards 3 bis 8 bleiben unverändert.
Scanner-Lernen und die erhaltene isolierte UAT-Ressource wurden nicht
angefasst.
