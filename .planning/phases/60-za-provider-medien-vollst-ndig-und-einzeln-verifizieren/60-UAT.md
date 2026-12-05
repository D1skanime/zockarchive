# Phase 60 UAT: Provider-Medien

Status: wartet auf menschliche Browser-UAT. Es gab keine Browser-Automation,
keine Live-Abfrage eines Fremdproviders, keinen Produktions-/NAS-/Team4S-Zugriff
und keinen Merge, Push oder Release.

## Neu/geändert

1. In einer nicht-produktiven Bibliothek mit einem bereits vorhandenen Libretro-
   Treffer `TITLE_SCREEN` in den Scan-Medien aktivieren und einen Scan auslösen.
   Ein gelieferter Named Title muss als Title Screen erscheinen bzw. für die
   vorhandenen Export-/Continue-Playing-Wege nutzbar sein; Named Snaps bleiben
   Screenshots und Named Logos werden weder Screenshot noch Hintergrund.
2. Bei einem vorhandenen, bestätigten IGDB-, Steam-, SteamGridDB-,
   ScreenScraper- oder LaunchBox-Inventar die explizite Medienaktualisierung
   auslösen. Ein zusätzlich beim Provider verfügbares Bild darf additiv
   erscheinen; bisherige Daten bleiben bei einem einzelnen Providerfehler
   erhalten. Keine Inventarlöschung zum Erzwingen der Suche erwarten.
3. Für vorhandene ScreenScraper-Mediendaten prüfen: fanart ist Artwork,
   wheel/wheel-hd ist Logo. Für LaunchBox aus dem konfigurierten
   Metadata.xml/index/CDN-Pfad prüfen: `Fanart - Background` ist Artwork und
   `Clear Logo` ist Logo. Eine öffentliche LaunchBox-HTML-Seite ist kein
   Prüfschritt.
4. Einen vom Nutzer gelöschten Provider-Kandidaten nach einer Aktualisierung
   prüfen: er bleibt für dieselbe Provideridentität und Rolle unterdrückt.
   Uploads, gewähltes Cover/Hintergrund und genau ein aktives Logo bleiben
   unverändert.
5. Falls ScreenScraper im Status grün, aber beim authentifizierten Medienzugriff
   403 meldet: als getrennten Account-/Zugriffsfehler erfassen. Nicht mehrfach
   wiederholen und keine Zugangsdaten ändern.

## Nur umgestellt, muss aussehen wie vorher

Für jeden Punkt ein Bildpaar `main` gegen Branch auf Desktop und Mobil ablegen:

1. Spielkopf mit aktivem Logo: Logo steht nur im Kopf, nicht im Hintergrund.
2. Screenshot- und Artwork-Galerie eines Spiels mit bestehenden Provider- und
   Upload-Medien: Reihenfolge, Auswahl und Upload-Darstellung bleiben erhalten.
3. Continue-Playing-Kachel und Pegasus-/Gamelist-Export eines Spiels mit einem
   vorhandenen ScreenScraper- oder ES-DE-Title-Screen: bestehende Darstellung
   und Pfadauflösung bleiben erhalten.

## Rückmeldung

Für jeden Befund Provider, Rolle, Aktion, Antwortklasse (bestätigt leer,
Providerfehler, nicht bestätigt oder Erfolg) und betroffene Plattform angeben.
Nach Freigabe folgen die bewusst zurückgestellten neuen Regressionstests für
Title-Screens, Inventar-Refresh, Unterdrückung, Idempotenz und Auswahlschutz.
