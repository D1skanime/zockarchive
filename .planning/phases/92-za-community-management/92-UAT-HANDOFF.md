# Root-UAT-Hinweise

Root übernimmt die Bereitstellung des Dev-Stacks ausschließlich über den zentralen
Portainer-Adapter und die Browser-Live-UAT. Der Adapter konnte in der Sandbox
seinen Lock nicht öffnen; ein Neustart wurde hier nicht durchgeführt. Die normale
Dev-Datenbank hat keine Community-Katalogdaten. Der Mensch hat ausdrücklich
entschieden: kein Import der Beispiele in diese Datenbank. Keine echten Dienste,
NAS-Vollscans oder externen Paketempfänger verwenden.

## Reproduzierbarer isolierter Paketpfad

Das in `ki-uat-keep.txt` registrierte Verzeichnis
`/home/d1sk/ki-run/data/jobs/za/261229-3c52/tmp/za-community-uat/` enthält
synthetischen Snapshot, gebundenes Widerrufsdelta und die ausführbaren Prüfdaten.
Auf dem Host im Checkout ausführen:

```sh
cd /home/d1sk/pc-game-download-portal
.venv/bin/python /home/d1sk/ki-run/data/jobs/za/261229-3c52/tmp/za-community-uat/sender.py
```

Voraussetzungen sind Docker und die lokal vorhandenen Images
`pc-game-download-portal-romm-dev:latest`, `mariadb:11` und `redis:7-alpine`.
Es werden keine Images heruntergeladen. Der Sender verwendet eine eigene flüchtige
SQLite-Datenbank und einen nur im Speicher erzeugten Testschlüssel. Der separate
Empfänger startet mit eigener temporärer MariaDB und Redis in einem internen
Netz, migriert sein Schema und verwendet den bestehenden Importpfad. Er prüft
signierten Import und Reimport, manipulierten Inhalt, falsche Basis, fehlendes
Delta und Rollback einschließlich lokaler Korrektur und unabhängigen Belegs;
anonyme Zugriffe werden abgewiesen. Die temporären Container und das Netzwerk
werden automatisch entfernt. Es wird kein Paket extern veröffentlicht und keine
laufende Dev-Datenbank beschrieben. Der Ablauf ist eine technische Prüfung und
keine Browserinstanz; Root stellt eine gegebenenfalls für die Live-UAT benötigte
separate Empfängerinstallation selbst bereit.

## Neu/geändert

- Community auf Desktop und Mobil: Katalog- und Sprachfilter, Beitrags- und
  Konfliktlisten, Sortierung und Seitenwechsel prüfen. Für Community-Abläufe
  benötigt Root eine isolierte Datenbasis; der normale Dev-Katalog ist leer.
- Auswahl und Ausschlüsse, Vorschau, Bestätigung, Fortschritt, Einzelergebnisse
  und geeignete Rücknahme prüfen; Identitäts- und Anbieter-Konflikte einzeln
  bearbeiten. Für einen isolierten Identitäts- oder Anbieter-Konflikt die
  Begründung eingeben, das Aktivieren der Entscheidungsbuttons und deren
  Bestätigungsablauf prüfen; ohne Begründung müssen die Buttons gesperrt sein.
- Direkte und mögliche Konfliktfolgen und unbekannte Reichweite unterscheiden;
  lokale Korrekturen und unabhängige Belege beim Widerruf erhalten.
- Herkunft, Kategorie, Gültigkeit, Prüfstand und Widerrufshistorie eines Belegs
  sowie Paketvorschau und Verlauf einschließlich Signaturstatus prüfen. Eine
  redaktionelle Freigabe allein darf kein Training auslösen.
- Intelligence Center `/intelligence`: Filter, Prüfliste und Falldetails im
  hellen und dunklen Theme auf Desktop und Mobil prüfen. Sie sollen wieder
  bläulich durchscheinend und lesbar sein. Adresse auf dem Host:
  `http://127.0.0.1:3100/intelligence`; außerhalb nur über bestehende Weiterleitung.

## Nur umgestellt, muss aussehen wie vorher

- Keine weiteren Bereiche wurden als reine Bausteinumstellung ausgewiesen.
  Die absichtlich geänderte Intelligence-Kartentönung steht oben.

Storybook und neue Tests folgen ausschließlich nach ausdrücklicher Anweisung
nach menschlicher Freigabe. Kein Release, Merge oder Push.
