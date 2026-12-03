---
id: 261203-rjl
title: Gate-12-Testzugriffe auf kanonische Extraktionsmodule umstellen
status: in_progress
---

# Gate-12-Testzugriffe auf kanonische Extraktionsmodule umstellen

## Anlass

Die Vollregression meldete mehrere systematische Fehler, weil Tests weiterhin
Attribute der ehemaligen `handler.scan_handler`-Monolith-Fassade patchen. Die
Produktmodule sind bereits fachlich getrennt; die Tests müssen deren tatsächliche
Laufzeitbesitzer adressieren. Zusätzlich fehlen in Manifest- und Range-Fixtures
die seit Beta21 erforderlichen Blockindexdaten.

## Plan

1. Die Gate-12-Befunde nach Eigentümermodul gruppieren und jede verbliebene
   Fassade-Patchstelle auf das Modul umstellen, das die jeweilige Funktion im
   Laufzeitpfad aufruft.
2. Manifest- und Response-Fixtures um `archive_etag`, Prüfsumme und
   Block-Digests ergänzen, damit sie den echten Blockindexvertrag abbilden.
3. Die betroffenen Gruppen gezielt ausführen und die JUnit-/Shard-Summaries auf
   die gemeldete Skip-Differenz prüfen. Keine Gate- oder Skip-Regel ändern.
4. Den Abschluss in STATE und SUMMARY dokumentieren und atomar committen.

## Akzeptanzkriterien

- Keine Gate-12-Fehlermeldung patcht mehr `handler.scan_handler` für einen
  ausgelagerten internen Besitzer.
- Manifest-Fakes enthalten die für Block- und Range-Prüfung benötigten Daten.
- Die gezielten betroffenen Testdateien sind grün.
- Die Skip-Zählung ist anhand der vorhandenen Shard-Evidenz nachvollziehbar
  dokumentiert.
