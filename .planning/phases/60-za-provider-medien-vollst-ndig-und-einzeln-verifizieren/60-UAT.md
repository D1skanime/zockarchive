# Phase 60 UAT: Provider-Medien

Status: Live-UAT am 2026-12-06 vom Menschen freigegeben. Die folgenden
ursprünglichen Handoff-Schritte bleiben als Prüfprotokoll erhalten. Kein Merge,
Push, Release oder neuer Produktcode gehört zu diesem Abschluss-Quick.

## Freigabe und Folgeabgrenzung

Die Freigabe umfasst den bisherigen Phase-60-Umfang auf
`ki/za-261205-f3bf`, einschließlich der UAT-Korrekturen und der danach
hinzugefügten direkten Regressionstests. Der Koordinator übernimmt als Nächstes
die volle Regression, `accept`, Main-Integration und die offizielle Beta.

Der belegte externe Libretro-Listingfehler bleibt offen: ein 404 wird sichtbar
gewarnt und bewahrt vorhandene Daten, ist aber kein bestätigter erfolgreicher
Named-Title-Abruf.

Der Cyberpunk-Kataloggrenzfall sowie die neue Medien-UX, maximal zehn zufällige
Covers, Artworks, Screenshots und Logos pro Spiel, ein separater Logos-Reiter,
löschbares Provider-Artwork und strikt getrennte Medientypen, sind ausdrücklich
ein neuer GSD-KI-Run auf neuem Branch. Sie sind nicht Teil dieser Freigabe und
werden hier weder implementiert noch als behoben ausgegeben.

## Root-Handoff vor Browser-UAT

- Checkout: Branch `ki/za-261205-f3bf`; die Produktcode-Revision mit
  statischen Nachweisen ist `d19ff06c5795`. Root bindet den laufenden Dienst
  vor UAT an den aktuellen Branch-Head.
- Bereits laufender Dev-Endpunkt: `http://127.0.0.1:3100`. Die Startseite und
  `/api/heartbeat` antworteten 200; geschützte Bibliotheksendpunkte antworten
  ohne Anmeldung 401.
- Die laufende Dev-Instanz konnte nicht sicher an Branch oder Commit gebunden
  werden. Root muss daher vor einer Bereitschaftsmeldung den Dienst auf diesem
  Commit starten bzw. seine Bindung bestätigen, sich regulär anmelden und eine
  vorhandene Bibliothek sehen. Keine Testdaten, Refreshes oder Provideraufrufe
  durchführen, bevor dieser Zustand bestätigt ist.
- Root führt die folgenden Schritte selbst im Browser auf Desktop und Mobil
  aus. Dieser Agent hat keinen Root-Browserzugriff und macht keine
  Sichtprüfungsbehauptung.

## Neu/geändert

1. Bei einem bereits lokal dokumentierten Libretro-`TITLE_SCREEN`-Zustand die
   vorhandenen Rollen und Pfade ansehen. Keinen Scan auslösen, falls er einen
   externen Providerabruf erzeugen würde. Die Scan-basierte Prüfung eines
   gelieferten Named Title bleibt dann offen; Named Snaps bleiben Screenshots
   und Named Logos werden weder Screenshot noch Hintergrund.
2. Vorhandenes, lokal gespeichertes IGDB-, Steam-, SteamGridDB-,
   ScreenScraper- oder LaunchBox-Inventar anhand der vorhandenen Rollen und
   Pfade ansehen. Keinen Refresh auslösen, wenn er einen externen
   Providerkontakt erzeugen würde. Die additive Entdeckung eines später
   verfügbaren Providerbilds, ein einzelner Providerfehler und der Erhalt des
   Bestands bleiben in dieser Dev-UAT offen; keine Inventarlöschung zum
   Erzwingen der Suche erwarten.
3. Für vorhandene ScreenScraper-Mediendaten prüfen: fanart ist Artwork,
   wheel/wheel-hd ist Logo. Für LaunchBox aus dem konfigurierten
   Metadata.xml/index/CDN-Pfad prüfen: `Fanart - Background` ist Artwork und
   `Clear Logo` ist Logo. Eine öffentliche LaunchBox-HTML-Seite ist kein
   Prüfschritt.
4. Einen bereits lokal dokumentierten, vom Nutzer gelöschten Provider-Kandidaten
   ohne neue Aktualisierung prüfen: er bleibt für dieselbe Provideridentität
   und Rolle unterdrückt. Die Refresh-basierte Suppression-Prüfung bleibt offen,
   wenn sie einen externen Providerkontakt auslösen würde. Uploads, gewähltes
   Cover/Hintergrund und genau ein aktives Logo bleiben unverändert.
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

## Vorbedingung für eine UAT-Bereitschaft

Root bestätigt separat: der Dev-Dienst stammt vom genannten Branch/Commit, ist
gesund, nach regulärer Anmeldung ist eine vorhandene Bibliothek verfügbar, und
mindestens ein geeigneter vorhandener Medienkandidat kann ohne Live-Provider-
Abfrage geprüft werden. Bis dahin sind die oben beschriebenen Abläufe und die
automatisierten Backend-Nachweise offen.

## Root-Retest nach UAT-Korrektur

1. Den laufenden Dev-Dienst auf den finalen Branch-SHA binden, als Admin
   anmelden und die bestehende Bibliothek bestätigen. Keine neue Umgebung,
   Datenbank oder Providerkonfiguration anlegen.
2. Einen einzelnen bereits bekannten Libretro-ROM mit aktivierter Titelrolle
   und nur Libretro auswählen. Falls der dokumentierte Listing-Endpunkt weiter
   404 liefert, muss das Operationsergebnis für genau diese ROM eine
   providerbezogene Warnung zeigen, der alte Titelbildpfad erhalten bleiben und
   kein `JobOK` ohne Warnung als Providererfolg gelten. Falls die Quelle
   erfolgreich antwortet, Rollen getrennt prüfen: Named Snaps als Screenshot,
   Named Titles als Title Screen und Named Logos nur als Logo. Höchstens den
   einen notwendigen Abruf ausführen und Einstellungen danach zurückstellen.
3. Die Operationseinträge und unveränderten Nachbar-ROMs prüfen. Nur die
   ausgewählte ROM darf Providerresultat, Publikation oder Checkpoint erhalten;
   Plattformfortschrittszähler allein sind kein Schreibbeleg.
4. In Scan Settings eine reversible Änderung bei etwa 553 × 615 mit Pointer
   oder Touch vornehmen. Die vorhandene Speichern- und Verwerfen-Aktion muss
   vollständig über BottomNav erreichbar sein. Danach die Änderung zurücknehmen
   und dieselbe Save-Bar bei Desktopbreite prüfen. Es gibt nur diese eine
   Save-Bar.
