# Root-UAT-Hinweise, Vorbereitung noch nicht abgeschlossen

Die Vorbereitung ist noch nicht abgeschlossen. Der zentrale Portainer-Adapter
wurde aufgerufen, konnte seinen Lock unter `/home/d1sk/.cache/portainer-ki`
innerhalb der schreibgeschützten Sandbox aber nicht öffnen; der Dev-Stack wurde
dabei nicht neu gestartet. Die laufende Dev-Datenbank enthält neun lokale Spiele,
aber keine Kataloggeneration, Katalogeinträge, Community-Belege oder Beiträge.
Keine echten Dienste oder neuen externen Metadaten abrufen.

Unter `$TMPDIR/za-community-uat/` liegen ein synthetischer lokaler Snapshot und
ein an ihn gebundenes Widerrufsdelta. Beide wurden nur in einer isolierten
In-Memory-Datenbank eingelesen; das Verzeichnis ist in `ki-uat-keep.txt`
registriert. Es wurde nichts in die dauerhafte Dev-Datenbank importiert. Ein
Import dort benötigt eine Klärung des ausdrücklich geltenden Schutzes dieser
Datenbank; eine isolierte Browser-UAT-Instanz ist ebenfalls untersagt.

- Community: auf Desktop und Mobil Katalog- und Sprachfilter, Beitrags- und
  Konfliktlisten sowie Sortierung und Seitenwechsel mit vorhandenen Daten prüfen.
- Eine begrenzte Auswahl erzeugen, einzelne Einträge ausschließen, Vorschau und
  Bestätigung vergleichen; Fortschritt, Einzelergebnisse und eine geeignete
  Rücknahme prüfen. Identitäts-/Anbieter-Konflikte einzeln ansehen.
- Folgen und Widerruf prüfen: direkte und mögliche lokale Auswirkungen gegenüber
  unbekannter Empfängerreichweite unterscheiden; unabhängige Belege und lokale
  Korrekturen müssen erhalten bleiben.
- Belege auf Herkunft, Kategorie, Gültigkeit, Prüfstand und Widerrufshistorie
  prüfen; eine redaktionelle Freigabe darf allein kein Training auslösen.
- Paketvorschau und Verlauf auf Basis-/Zielgeneration, Signaturstatus,
  Änderungen und ausgeschlossene Konflikte prüfen. Die separate technische
  Empfängerbeobachtung ist im Review dokumentiert; keine externe Verteilung.
- Intelligence Center: `/intelligence` im hellen und dunklen Theme sowie auf
  Desktop und Mobil öffnen. Filter, Prüfliste und Falldetails sollen wieder
  bläulich durchscheinend und lesbar sein. Die laufende Dev-Vite-Oberfläche
  lieferte die Änderung unter `http://127.0.0.1:3100/intelligence`; Zugriff von
  außerhalb des Hosts benötigt die bestehende Weiterleitung.

Storybook und neue Tests folgen nur nach ausdrücklicher Anweisung nach der
menschlichen Freigabe. Kein NAS-Vollscan, Release, Merge oder Push.
