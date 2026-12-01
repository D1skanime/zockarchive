---
quick_id: 261201-jcq
title: Scan-Auswahlfelder nach Live-UAT wieder sichtbar und bedienbar machen
status: complete
---

# Scan-Auswahlfelder wiederhergestellt

## Ursache

Die sichtbaren Feldregeln lagen nach der Select-Aufteilung als `scoped`-CSS in
`ZASelect.vue`, während die tatsächliche Feldstruktur in
`ZASelectActivator.vue` gerendert wird. Dadurch erhielten Feld, Auswahlzeilen
und Adornments nicht das Scope-Attribut ihrer Regeln. Auf der echten Scan-Seite
fehlten daher Rahmen, Mindesthöhe sowie Hover- und Fokusdarstellung trotz
vorhandener Aktivator-Logik.

## Umsetzung

- `ZASelectField.css` wird jetzt beim DOM-besitzenden `ZASelectActivator`
  eingebunden. Die gemeinsame Select-Logik, Menüpositionierung, Tastaturpfade,
  Auswahlwerte und Löschereignisse wurden nicht verändert.
- Plattformen, beide Anbietergruppen und der Scan-Typ verwenden sichtbare
  gestapelte Labels. Die vorhandenen vollständigen Activatorflächen behalten
  Chevron, Rahmen und die gemeinsamen Hover-/Fokuszustände.
- Die bestehende `selectedList`-Darstellung und ihre separaten, propagations-
  gestoppten Einzelentfernen-Aktionen bleiben erhalten; es wurde kein neuer
  Scan-spezifischer Selector angelegt.
- Die Frontend-Architekturdokumentation ordnet die scoped Feldstile nun
  ausdrücklich dem Activator zu.

## Verifikation

- `trunk fmt` und `trunk check --no-fix` für die geänderten Vue-/CSS-Dateien —
  erfolgreich.
- `npm --prefix frontend run typecheck` — erfolgreich.
- `npm --prefix frontend run build` — erfolgreich; vorhandene Warnungen zu
  `:deep`, großen Chunks und einer Drittanbieter-`eval`-Stelle blieben
  unverändert.
- Der laufende `pgdp-dev`-Vite-Server protokollierte HMR-Updates für
  `ZASelect.vue`, `ZASelectActivator.vue` und `ScanViewContent.vue`; damit ist
  belegt, dass der Dev-Build die Änderungen geladen hat.
- Keine Testsuite und keine neuen Tests vor der Live-Abnahme. Eine eigene
  Browserprüfung oder Screenshots wurden gemäß der projektspezifischen
  Vor-UAT-Regel nicht ausgeführt.

## Menschliche UAT

Auf `/scan` auf Desktop und Mobil: Plattformen und Anbieter auswählen, fünf
Namen als getrennte Zeilen sehen, genau einen davon entfernen, danach Text,
Leerraum und Chevron jedes Activators sowie Scan-Typ anklicken und per Tastatur
öffnen. Clear/Entfernen darf weder das Menü öffnen noch fremde Auswahlwerte
löschen.
