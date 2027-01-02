# Plan 96-02: technischer Zwischenstand

Plan 02 ist **nicht abgeschlossen**. Die vorhandenen Schutzschranken bleiben
geschlossen. Die aktuelle Implementierung und die folgenden Nachweise sind
Teilergebnisse; sie belegen keine vollständige Abdeckung aller Schreibpfade.

## Änderungen

- Inventarisierte und nicht-fordergebundene Identifikationsabläufe reservieren
  die Quellidentität vor ROM-Sperren und vergleichen vorbereitete Zeilenwerte
  nach einer Wartezeit erneut. Eigene Transaktionen schreiben ihren Nachweis
  nur nach Commit fort; Rollbacks übernehmen ihn nicht.
- Für reine Quellidentitätsänderungen und pro Quelle begrenzte Scanarbeit werden
  gemeinsame Plattform-, Root- und lokale Schreibreservierungen verwendet.
  Ein Dateiscan mit bereits vorhandener Plattform schreibt diese nicht erneut.
- Die Abschlussbehandlung liegt innerhalb des Identitätsvertrags. Die
  Architektur beschreibt den Vertrag und die derzeit offenen Grenzen.
- Eine Wiederzuordnung reserviert alte und neue Identität gemeinsam und prüft
  die geladene alte Zeile erneut. Quelländerungen reservieren zusätzlich die
  gespeicherte physische Identität. Description-Retries binden vor asynchroner
  Arbeit die geladene ROM-Inkarnation und Inventar-ID in den Guard ein.

## Ausgeführte Prüfungen

- Isolierte MariaDB: bestehender Fall
  `test_real_rq_worker_indexes_first_generated_game[False]` bestanden.
- Isolierte MariaDB: temporäre deterministische Probe des echten RQ-Quick-Scans
  gegen eine konkurrierende Korrektur bestanden. Ein beobachteter Lock-Wait
  ging der Freigabe voraus; der Scan endete mit Konflikt und legte den alten
  Quellschlüssel nicht erneut an.
- Isolierte MariaDB: bestehende Fälle
  `test_failure_before_parent_retirement_rolls_back_classification_and_checkpoint`
  und `test_revoked_attempt_preserves_parent_and_has_no_classification` bestanden.
- Isolierte PostgreSQL-Proben `$TMPDIR/za96-scan-evidence-run.sh` und
  `$TMPDIR/za96-rebind-run.sh`: alte Zeilenwerte trotz identischem Zeitstempel,
  Commit, Rollback, konkurrierende Neuanlage, physische Identität und parallel
  einfügbare unabhängige Identitäten geprüft. Der Non-Folder-Nachweis überprüft
  die transaktionale Guard-Funktion, keinen vollständigen Identifikationslauf.
- Dieselben PostgreSQL-Proben bestätigten eine tatsächliche Wiederzuordnung mit
  `update_rom`, Ablehnung geänderter alter Zeilen auch bei gleichem Zeitstempel,
  Warteverhalten auf der physischen Alias-Identität sowie gemeinsam gehaltene
  Plattform-/Root-Sperren für die Entfernung.
- Isolierte MariaDB: bestehende Retry-Prüfungen für geändertes Inventar und
  einen abgebrochenen Versuch sowie der vorhandene Katalogentfernungstest für
  Nutzerdaten und Quellmanifest bestanden.
- Python 3.13 `compileall` für Backend-Handler, Datenbank-Dekorator und geänderte
  Scan-Endpunkte sowie gezielte Black- und isort-Prüfungen bestanden.

## Offene Nachweise

- Ein kompletter Quick-Scan auf Quelle B während einer laufenden Korrektur von
  Quelle A wurde nicht bestanden. Der einmalige Nachlauf endete mit einer
  gefilterten Assertion ohne erhaltenen Rohbericht; Zeitlimit- und
  Auswertungsursache sind nicht abschließend trennbar. Kein weiterer Nachlauf.
- Nicht-fordergebundene Wiederzuordnung einer fehlenden Quelle sowie vollständiger
  Non-Folder-Identifikations- und Wiederholungsablauf sind nicht nachgewiesen.
- Der technische Abschlussbericht, Wave-2-Gate und die vollständige
  Writer-Abdeckung sind weiterhin offen. Diese Datei ist keine SUMMARY oder
  VERIFICATION und ersetzt keine menschliche Abnahme.
