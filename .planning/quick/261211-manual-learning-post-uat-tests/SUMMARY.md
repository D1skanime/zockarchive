---
id: 261211-manual-learning-post-uat-tests
type: quick
status: complete
---

# Tests: abgenommenes manuelles Metadatenlernen

## Abdeckung

- Eine erfolgreiche A-zu-B-Auswahl übergibt den vollständigen Originaldateinamen
  sowie den ersetzten Provider und die ersetzte ID als explizite negative
  Evidenz an den Lernspeicher.
- Ein explizites Unmatch widerruft nur bei vollständiger Metadatenleerung und
  übergibt ROM, Plattform und den unveränderten Originalkontext. Eine partielle
  Metadatenänderung kann keinen Widerruf auslösen.
- Die vorhandene Suchroute bewertet eine stabile Zweikandidatenmenge direkt:
  der bessere ähnliche Treffer wird vorgeschlagen, die lexikalisch dominierte
  Alternative bleibt offen und erhält keine erfundene Lernbegründung.

## Nachweis

- Scoped `trunk fmt` und `trunk check`: grün.
- Isolierter Phase-34-Lauf der drei neuen beziehungsweise direkt betroffenen
  Dateien: 16 bestanden, 0 fehlgeschlagen, 0 übersprungen.

## Grenzen

Keine Produktdatei, Browser-Automation, Storybook-Datei oder UAT-Ressource
wurde geändert. Scanner-Lernen bleibt der separate Folgeauftrag.
