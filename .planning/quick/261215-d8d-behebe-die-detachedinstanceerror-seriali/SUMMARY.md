---
quick_id: 261215-d8d
job_id: 261214-67de
status: complete
---

# Detached Download-Order-Serialisierung: Summary

`create_or_get_order` gab ein ORM-Objekt aus seinem abgeschlossenen
`@begin_session`-Transactionbereich zurück. Die Endpoint-Serialisierung las
danach unter anderem `manifest.order.entries`, `entries`, `attempts` und das
ROM. Nicht bereits geladene Beziehungen konnten deshalb als
`DetachedInstanceError` fehlschlagen, obwohl die Auftragserstellung selbst
gelungen war.

Der Handler erzeugt jetzt eine gezielte Response-Projektion. Sie materialisiert
ROM, Manifestplan, Order-Einträge und Attempt-Historien noch innerhalb der
Repository-Session. Dieselbe Projektion wird für neue und wiederverwendete
Orders sowie für Einzel- und Listenabrufe eingesetzt. Es gibt keine längere
Sessiondauer und keine Änderung an Berechtigungen oder Locks.

## Nachweise

- Gezielter echter Endpoint-Test über den unterstützten, temporären
  Phase-34-Harness: neuer Order, vorhandener Order, Claim, Finish und Liste
  überqueren jeweils die Sessiongrenze erfolgreich.
- Python-Syntaxprüfung und gezielter `trunk check` für Handler, Endpoint-Test
  und Architektur-Dokumentation erfolgreich.
- Der normale Dev-Heartbeat unter `http://127.0.0.1:3100/api/heartbeat`
  antwortet mit HTTP 200.
- Keine Dev-Datenbank, kein Konto, keine Bibliothek und keine separate
  Download-UAT wurden verändert oder neu aufgebaut.

## Offen für Root-UAT

Im angemeldeten normalen Dev bei Diablo IV nur `Diablo IV.nfo` auswählen und
über **Download starten** den vollständigen Manifest-zu-Order-zu-Claim-Pfad
prüfen. Danach die 33-Byte-ISO einzeln prüfen. Die im Auftrag genannten
SHA256-Werte und Größen sind gegen die tatsächlich heruntergeladenen Dateien
zu vergleichen. Der Dateien-Reiter-NFO-Abgleich bleibt nach einem erfolgreichen
Download mit einem regulären Windows-Schnellscan separat zu prüfen.
