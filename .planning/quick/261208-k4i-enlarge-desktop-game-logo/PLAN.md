---
id: 261208-k4i
title: Enlarge desktop game logo
status: in_progress
---

# Desktop-Spiellogo vergrößern

## Umfang

Nur das ausgewählte Spiellogo im Detailkopf wird auf Desktop etwa 35 Prozent
größer dargestellt. Die bestehende Höhengrenze von zwei `4xl`-Tokens wird auf
2,7 Tokens angehoben; `object-fit: contain` und die bestehende Breitenbegrenzung
erhalten Seitenverhältnis und begrenzen unterschiedliche Logoformate. Mobile
setzt ausdrücklich die bisherige Höhengrenze zurück.

## Umsetzung

1. Desktop-Höhengrenze des Detail-Spiellogos erhöhen, ohne globales ZA-Branding,
   Hero-Höhe, Kopf- oder Aktionslayout zu ändern.
2. Mobil die frühere Grenze und Anordnung explizit bewahren.
3. Frontend-Architekturdokumentation aktualisieren.

## Nachweisgrenzen

Keine Tests oder Testsuite vor Live-UAT. Typecheck, Build und Diff-Prüfung
laufen gezielt. Root/Mensch besitzt die angemeldete Browser-Sitzung; keine
Cookies, Sitzung oder Browser-Harness werden eingerichtet.
