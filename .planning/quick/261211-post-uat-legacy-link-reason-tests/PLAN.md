---
id: 261211-post-uat-legacy-link-reason-tests
type: quick
status: complete
---

# Post-UAT-Verträge für alte Lernlink-Gründe

## Anlass

Die menschliche Live-UAT hat die Normalisierung eines vorhandenen historischen
Lernlinks und dessen sprachabhängige Anzeige freigegeben. Nach der Freigabe
werden ausschließlich direkte Verträge ergänzt; Produktcode bleibt unverändert.

## Plan

1. Den API-Vertrag für einen gespeicherten deutschen Altwert prüfen: bekannte
   Altwerte liefern den stabilen Reason-Code, ohne die gespeicherte Evidenz zu
   mutieren. Unbekannte Werte bleiben sichtbar statt stillschweigend als Code
   fehlinterpretiert zu werden.
2. Den vorhandenen reinen Frontend-Reason-Mapper für den bekannten Code und
   für unbekannte Werte prüfen. Keine Komponenten rendern oder Browserklicks
   simulieren.
3. Nur diese betroffenen Testdateien ausführen, Ergebnis dokumentieren und
   committen.
