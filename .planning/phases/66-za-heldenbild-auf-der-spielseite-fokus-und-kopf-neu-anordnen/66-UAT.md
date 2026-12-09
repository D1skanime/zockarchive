# Browser-UAT: Heldenbild und Spielkopf

Die Browser-UAT durch den Menschen ist maßgeblich. Es gibt keinen automatisierten
Browser-Schritt in diesem Auftrag. Bitte mit aktivierter v2-Oberfläche prüfen.

## Neu/geändert

- Spiele 22 (Baldur's Gate 3), 24 (Cyberpunk 2077) und 25 (Diablo IV) bei 1366,
  1920, 2560 und 3440 Pixel Fensterbreite öffnen. Das Heldenmotiv und insbesondere
  Köpfe müssen weitgehend vollständig bleiben, während Titel, Plattform und
  Aktionen lesbar außerhalb der Motivfläche liegen.
- Bei 1366 x 768 und 1920 x 1080 prüfen, dass Reiterleiste und der Beginn der
  Übersicht/Beschreibung im ersten sichtbaren Bereich erscheinen.
- Im Medien-Reiter mehrere Heldenbilder nacheinander auswählen. Höhe und Fokus
  müssen nach jeder Auswahl sofort zum aktiven Bild wechseln.
- Mit Bearbeitungsrecht im Heldenbild-Vorschaubild einen Fokus per Klick setzen,
  die Seite neu laden und die erhaltene Markierung sowie Darstellung prüfen.
  Danach "Zurücksetzen" wählen und den Standardfokus prüfen.
- Bei Spiel 1 (Kirby's Dream Land, ohne Heldenbild) prüfen, dass der Aufbau dem
  bisherigen Verlauf entspricht, das Cover aber dieselbe Desktopgröße wie mit
  Heldenbild hat.
- Bei allen vier Spielen prüfen: kein dunkler Rahmen um das Heldenbild, kein
  harter dunkler Streifen unter der Navigation, keine senkrechte Kante am rechten
  Rand der Cover-Spalte und kein Überdecken von Reitern oder Inhalt durch das
  Cover.
- Mit 390 Pixel Breite prüfen: Heldenbild oben, sichtbarer Fokus, erreichbare
  Funktionen und keine abgeschnittenen Inhalte.

## Nur umgestellt, muss aussehen wie vorher

Für jeden Punkt unten je ein Bildpaar bei gleicher Route, gleichem Spiel,
gleicher Fenstergröße und gleichem Theme ablegen: `main` links, Branch rechts.
Die Paare gehören zur menschlichen UAT-Dokumentation, nicht zu einem automatischen
Screenshot-Lauf.

- Medienkatalog neben dem neuen Heldenfokus, insbesondere Upload, Auswahl,
  Löschen, Herkunftskennzeichnung und Vorschauen.
- Reiterverhalten, URL-Tab-Persistenz, vorhandene Tab-Inhalte und Aktionsabläufe
  auf Desktop und Mobil.
- Bestehende Bewertungs-, Status- und Spielzeit-Aktionen auf Desktop und Mobil.
- Bestehende Routen zu Spiel, Medien und benachbarten Spielseiten auf Desktop und
  Mobil.

## Abweichungen vom Zielbild

- Keine bekannte fachliche Abweichung. Der linke Bereich verwendet weiterhin die
  vorhandenen Datenquellen für Kennzahlen und ähnliche Spiele. Zusätzliche
  verwandte Kategorien bleiben im Übersichtsreiter, weil sie dort einen eigenen
  Datenvertrag besitzen.
