---
id: 261208-jt0
title: Repair mobile Hero header and no-Hero contrast
status: in_progress
---

# Mobilen Hero-Kopf und No-Hero-Kontrast korrigieren

## Befund

Auf Mobilgeräten begrenzt die Desktop-Hero-Höhe den gesamten gestapelten
Kopfinhalt. Dadurch liegen Header und Aktionen hinter dem Clip, obwohl sie im
DOM existieren. Die Hero-Bildfläche muss separat begrenzt bleiben, während
Cover und funktionaler Header natürlich weiterfließen. Ohne Hero verwendet der
Header zudem einen seitlichen Verlauf mit harten oberen und unteren
Rechteckkanten.

## Umsetzung

1. Im mobilen Hero-Zustand nur die Hintergrund-Bildfläche bei 300px begrenzen;
   Cover, Logo, Navigation und Aktionsleiste dürfen anschließend unbeschnitten
   in ihrem bestehenden Stapel weiterfließen.
2. Den No-Hero-Header-Hintergrund durch eine weiche lokale Radialabdunklung
   ersetzen, die Lesbarkeit erhält, ohne eine erkennbare dunkle Karte zu bilden.
3. Den vorhandenen mobilen Status-Button als bestehenden Zugang zu Abschluss,
   Bewertung und Schwierigkeit festhalten: Er öffnet bereits das Status-Sheet
   mit den drei Metrik-Abschnitten; es ist keine zweite Bedienarchitektur nötig.
4. Die Architektur-Dokumentation aktualisieren.

## Nachweisgrenzen

Keine Tests und keine Testsuite vor der Live-Abnahme. Nur Typecheck, Build und
Diff-Prüfung laufen. Root/Mensch besitzt die angemeldete Browser-Sitzung; keine
Cookies, Sitzung oder Browser-Harness werden eingerichtet.
