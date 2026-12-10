---
quick_id: 261210-vog
title: Isolierte Frontend-Vitest-Gruppen mit Prozessbeleg messen
status: complete
---

# Isolierte Frontend-Vitest-Gruppen mit Prozessbeleg messen

## Anlass

Zwei historische Vollversuche lieferten vollständiges grünes Vitest-JSON, aber
der neue Prozess-Sidecar war beim zweiten Versuch zeitlich noch nicht
installiert. Die Exitursache darf daher nicht geraten und die Vollsuite nicht
blind wiederholt werden.

## Vorgehen

1. Zeitstempel von Runner-Ergänzung und zweitem Versuch vergleichen, um die
   fehlende rückwirkende Prozessprovenanz einzuordnen.
2. Drei kleine, über die Frontend-Suite verteilte Dateigruppen durch den
   aktualisierten `checked_process` ausführen und die unveränderlichen
   Exitcode-/Signal-/Hash-Sidecars auswerten.
3. Nur bei einer gemessenen, konkreten Ursache eine weitere Maßnahme ableiten;
   keine Vollfrontend- oder Backend-Regression starten.
