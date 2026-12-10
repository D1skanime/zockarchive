---
quick_id: 261210-qsj
title: Abgenommene Hero-Breitbildgeometrie direkt regressionsgesichert
status: complete
---

# Abgenommene Hero-Breitbildgeometrie direkt regressionsgesichert

## Umsetzung

`useHeroStageGeometry.test.ts` prüft nun direkt den freigegebenen Fehlerfall:
Eine 3840x1240-Quelle bei 3440x1308 erhält die höhenbegrenzte Bühne mit
588,6 px Höhe und ihre natürliche Breite von 1822,761 px. Die Prüfung stellt
zusätzlich sicher, dass diese Breite kleiner als die breite
Kompositionsrahmenbreite bleibt.

Es wurde ausschließlich eine Testdatei ergänzt. Der vorhandene Banner-Test
bleibt der direkte Nachweis für Bild- und WebM-Metadatenhandler,
Fokusübernahme und Fehlerpfad.

## Nachweis

Ausgeführt wurden ausschließlich die direkt betroffenen Dateien:

```text
npm run test -- src/v2/components/GameDetails/useHeroStageGeometry.test.ts src/v2/components/GameDetails/GameHeroBanner.test.ts
```

Ergebnis: 2 Testdateien, 8 Tests bestanden.

## Abgrenzung

Keine Produktdatei, Migration, Story oder Test-Simulation wurde geändert. Die
bestehende Root-Live-Freigabe bleibt gültig; die vollständige Regression bleibt
bei ki-run.
