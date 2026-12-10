---
quick_id: 261210-qsj
title: Abgenommene Hero-Breitbildgeometrie direkt regressionssichern
status: complete
---

# Abgenommene Hero-Breitbildgeometrie direkt regressionssichern

## Anlass

Die Root-Live-UAT hat den Hero-Fix freigegeben. Die schmale, natürliche
Medienbreite bei 3840x1240 im 3440x1308-Fehlerfall ist die Logikgrundlage dafür,
dass die Seitenmaske an den sichtbaren statt an den breiten Kompositionsrahmen
gebunden bleibt.

## Vorgehen

1. Ausschließlich den direkten Composable-Test für die Hero-Bühnengeometrie um
   den abgenommenen Breitbildfall ergänzen.
2. Die berechnete Höhenbegrenzung, natürliche Bildbreite und das Ausbleiben einer
   Streckung auf Rahmenbreite direkt prüfen.
3. Nur den neuen bzw. direkt betroffenen Composable-Test sowie den vorhandenen
   Banner-Handler-Test ausführen. Kein Produktcode und keine vollständige Suite.
