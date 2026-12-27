---
id: 261227-adf
status: complete
---

# Post-UAT Direkt-Tests für offizielle Community-Paketfreigabe

## Klassifikation

- **Direkte Backend-Tests:** Signaturprüfung vor Paketverarbeitung,
  Shard-/Manifest-Fehler, lokale Namespace-Sperre, RQ-Importargumente sowie
  Besitzer- und Deaktivierungsfehler der Kurationsendpunkte.
- **Übersprungen:** Vue-Layout, responsives Erscheinungsbild, native
  Dateiauswahl und Klickabläufe. Diese wurden live abgenommen und sind nach
  Vorgabe keine Simulations- oder Snapshot-Testziele.
- **Keine Storybook-Arbeit:** ZockArchive, keine Team4S-Grund- oder
  zusammengesetzten Bausteine in diesem Auftrag.

## Umsetzung

1. Direkte Handler-Tests für den offiziellen Import ergänzen. Sie prüfen
   Argumente, Reihenfolge, unveränderte Manifestbytes und Fehlerpfade, ohne
   eine eigene Signaturimplementierung oder echte Schlüssel zu verwenden.
2. Die vorhandenen Endpoint-Tests um Besitzergrenze, deaktivierte Kuration und
   den offiziellen Importauftrag erweitern; den Worker direkt mit gültiger und
   ungültiger Nutzlast prüfen.
3. Nur die neuen und unmittelbar betroffenen Backend-Testdateien über den
   vorhandenen isolierten MariaDB-Harness ausführen, Ergebnisse dokumentieren
   und committen.
