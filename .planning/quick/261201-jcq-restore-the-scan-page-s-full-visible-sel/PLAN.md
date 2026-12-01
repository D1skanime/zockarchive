---
quick_id: 261201-jcq
title: Scan-Auswahlfelder nach Live-UAT wieder sichtbar und bedienbar machen
status: complete
---

# Scan-Auswahlfelder wiederherstellen

## Befund

Die Feldregeln von `ZASelectField.css` sind als `scoped`-Stile am
`ZASelect`-Parent eingebunden, obwohl die zugehörigen DOM-Elemente seit der
Komponentenaufteilung in `ZASelectActivator` gerendert werden. Vue versieht
deren innere Elemente daher nicht mit dem Scope-Attribut des Parents. Die
Regeln für Rahmen, Höhe, Hover und Fokus greifen nicht verlässlich in der
Scan-Seite. Dies erklärt die UAT-Meldung über verschwundene bzw. nur teilweise
erkennbare Auswahlflächen.

## Aufgaben

1. Feld-CSS an den Activator verlagern, der die betroffenen DOM-Elemente
   rendert; Menü-Stile und öffentliche Select-Verträge bleiben unverändert.
2. Die Scan-Verwendungen mit sichtbaren, dauerhaft beschrifteten Select-Feldern
   konfigurieren, damit Plattformen, Anbieter und Scan-Typ einen klaren Rahmen,
   Dropdown-Hinweis und die vorhandenen Fokuszustände haben.
3. Den gemeinsamen selektierten-Listenmodus für benannte Einträge und gezielte
   Entfernen-Aktionen technisch prüfen, formatieren, bauen und ehrlich für die
   menschliche Desktop-/Mobil-UAT dokumentieren.

## Akzeptanzkriterien

- Die komplette sichtbare Activator-Fläche trägt wieder Feldrahmen, Mindesthöhe,
  Hover und Fokus und verarbeitet weiterhin Click, Tastatur und gezielte
  Entfernen-Aktionen getrennt.
- Plattform- und Anbieterwerte bleiben als benannte, einzeln entfernbaren
  Listenzeilen; der Scan-Typ bleibt ein sichtbarer vollflächiger Select.
- Keine Scan-, Bibliotheks- oder Provider-Daten und keine Operationen werden
  verändert.
