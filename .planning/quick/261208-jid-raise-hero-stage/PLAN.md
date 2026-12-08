---
id: 261208-jid
title: Raise desktop Hero stage
status: in_progress
---

# Desktop-Hero näher an die Navigation rücken

## Ausgangslage

Der Hero-Stage beginnt nach der für die feste Navigation reservierten Fläche
zusätzlich mit 20px Detail-Abstand. Das Hero-Medium blendet in seinen ersten
12% ohnehin transparent ein. Für die gewünschte engere Desktop-Komposition
kann die Stage daher um 32px angehoben werden: Der transparente Maskenbereich
liegt unter der Navigationsreserve, das tatsächlich sichtbare Motiv bleibt
darunter mit Sicherheitsabstand.

## Umsetzung

1. Nur im Desktop-Hero-Zustand den Detailbereich um 32px anheben und dessen
   berechnete Höhe im selben Maß erweitern, damit Hero, Tabs und unterer
   Hintergrund gemeinsam höher beginnen und keine Fläche verloren geht.
2. Mobile sowie Details ohne Hero ausdrücklich im bisherigen Abstand belassen.
3. Die Architektur-Dokumentation um die maskenbewusste Desktop-Ankerung
   ergänzen.

## Nachweisgrenzen

Keine Tests oder Testsuiten vor der Live-Abnahme. Gezielt laufen Typecheck,
Build und Diff-Prüfung. Die authentifizierte Browser-UAT bleibt bei Root/Mensch;
es werden keine Cookies, Sitzungen oder Browser-Harness eingerichtet.
