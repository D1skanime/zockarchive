# Phase 75 Root-UAT: Standarddownload

## Zugang und Vorbereitung

- Adresse: `http://127.0.0.1:32772`
- Isoliertes Compose-Projekt: `za75-download-261214-67de`
- Quelle: die in der joblokalen Fixture dokumentierten, ausschließlich
  synthetischen Dateien. Sie ist im UAT-Stack schreibgeschützt eingehängt.

1. Öffne die Adresse in Firefox, durchlaufe den normalen ZA-Setup-Ablauf und
   lege den isolierten Administrator an. Kein Zugang aus einem anderen Stack
   verwenden.
2. Ordne den entdeckten `win`-Ordner über die normale Einrichtung zu und führe
   den normalen Scan ohne Metadatenanbieter aus.
3. Öffne das Spiel `ZA-Standarddownload-UAT`. Vergleiche Namen, Größen und, wo
   im Manifest vorhanden, SHA-256 gegen die Fixture. Die Archiv-ähnlichen
   `.rar`-Dateien sind ausdrücklich keine echten Archive.

## Neu/geändert

- In Firefox und getrennt in einem unterstützten Chromium-Browser: starte
  `README.txt`, `RELEASE.NFO`, beide Archivteile und mehrere Originale. Jede
  Datei muss einzeln mit Originalname erscheinen, ohne ZA-Rohteile,
  Rekonstruktionsschritte oder implizites ZIP.
- Lade `ZA-UAT-Original.iso`: Es muss genau eine `.iso` bleiben. Vergleiche
  Endgröße und SHA-256 aus dem Manifest. Die Oberfläche darf nur
  Browserübergabe/serverseitig beobachtete Auslieferung zeigen, nicht lokal
  gespeichert, geprüft oder fertig.
- Unterbrich nativ im Browserdownloadmanager und setze fort. Prüfe Seitenwechsel,
  Reload, Tab-Schließen und Browserneustart jeweils getrennt. ZA darf keinen
  Browser-Pause-, Abbruch- oder lokalen Abschlussstatus vortäuschen.
- Bei mehreren Starts: prüfe die Browserberechtigung für automatische Downloads.
  Bei Blockade muss jede Originaldatei eine sichtbare Einzelstart-/Retry-Aktion
  haben. Wiederhole nur die betroffene Datei und prüfe den Verlauf nach Reload.
- Nach einer erneuten Anmeldung und nach einem Rechtewechsel: prüfe, dass kein
  Resume verschiedener Versionen möglich ist und eine klare Aktion erscheint.
  Prüfe einen Source-Stale-Fall getrennt nach lokaler, kontrollierter
  Quellenänderung.
- Prüfe mit `ZA-UAT-Range-Offset.iso` einen Range-Start jenseits 4 GiB. Das ist
  nur ein Header-/Offset-Fall, kein 120-GB-Transfer. Bei falschem `If-Range`
  muss der sichere Vollstart bzw. ein klarer Stale-Fall folgen.
- Prüfe globale Downloadansicht und Spielprojektion nach Reload bei 390 px,
  Tablet, Desktop und Breitbild: Namen, Pfade, Zahlen, Zustände und Aktionen
  bleiben erreichbar; kein Seitenüberlauf.

## Nur umgestellt, muss aussehen wie vorher

- Bestehende Spielansicht außerhalb des Downloadabschnitts, Desktop und Mobil.
- Bestehende globale `/downloads`-Hierarchie, Desktop und Mobil, abgesehen von
  den geänderten ehrlichen Statusbezeichnungen und Einzelaktionen.
- Bestehende Bibliotheks-, Metadaten-, Hero-, Datei- und Medienansichten,
  Desktop und Mobil.

Für jeden Punkt dieser Liste benötigt Root ein Bildpaar von `main` und diesem
Branch in gleicher Desktop- bzw. Mobilgröße. Der Agent erstellt keine Bilder
und behauptet keine Sichtprüfung.

## Offene Grenzen

- Kontrollierter Browserabsturz/Rechnerneustart ist nicht vorbereitet oder
  bestanden, bis Root ihn ausdrücklich selbst ausführt.
- Kein 120-GB-Durchsatznachweis. Die Sparse-Datei belegt keinen tatsächlichen
  120-GB-Transfer.
- Der Agent hat weder Browser noch Browserdownloadmanager bedient. Ergebnisse
  sind erst nach der Root-UAT gültig.
- Nach einer erfolgreichen Root-UAT dürfen die aufgeschobenen gezielten Tests,
  Storybook-Artefakte und die ki-run-Regression ausdrücklich beauftragt werden.
