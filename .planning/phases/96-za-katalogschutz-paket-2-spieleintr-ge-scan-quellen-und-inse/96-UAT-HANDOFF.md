# Katalogschutz Paket 2: isolierte UAT

Die nachfolgenden Nachweise sind technische Vorprüfungen, keine menschliche Freigabe. Beide Korrektur-Guards bleiben geschlossen; Pakete 3–6, produktive Änderungen und Release sind nicht Teil dieses Auftrags.

## Fixture und Durchführung

`python3 backend/tools/za_catalog_source_uat.py --collection` führt die beiden Commit-Races aus; `python3 backend/tools/za_catalog_source_uat.py --collection-rollback` führt den Rollback gesondert aus. Voraussetzungen sind Docker und die lokal vorhandenen Images des isolierten Phase-34-Profils. Die Fixture erstellt ein eigenes internes Netzwerk, MariaDB und Redis sowie ein nur lesbares künstliches Verzeichnis unter `$TMPDIR`; sie räumt diese Ressourcen anschließend auf. Es werden weder NAS noch gemeinsamer Katalog verwendet. DNS wird auf lokale Testdienste beschränkt, Providerzugriffe werden durch feste Antworten ersetzt oder verweigert. Keine Zugangsdaten oder aufgelöste Konfiguration ausgeben oder speichern.

`python3 backend/tools/za_catalog_source_uat.py --retry` prüft zusätzlich einen eigenständigen Einzelspiel-Retry: Der erste echte RQ-Worker erzeugt den gespeicherten Retry-Marker und wird vor dessen Ausführung kontrolliert unterbrochen. Danach setzen Recovery und ein zweiter echter Worker dieselbe Operation fort und speichern eine feste künstliche Beschreibung. Die Ausgabe muss `retry_first_worker_failed_as_planned`, `natural_retry_checkpoint` und `retry_completed` mit `completed` in dieser Reihenfolge zeigen. Der Lauf simuliert einen Provider und einen kontrollierten Fehler; er ist kein Sammlungsszenario und führt keine Netzwerkabfrage aus.

Die Quelle `GB GameBoy/DE - Version` enthält drei künstliche GB-Dateien und eine M3U, die sie vollständig als eine Gruppe referenziert; daneben existiert ein unabhängiges Einzelspiel. Die reguläre Inventarisierung erkennt die Gruppe als verschachtelten Kandidaten. Ohne diese Gruppierung erkennt sie drei eigenständige Spiele und lehnt den historischen Elterneintrag zu Recht vor der Sperre als Überlappung ab; keine Schutzprüfung wird umgangen. Die M3U ist eine technische Fixture zur reproduzierbaren Prüfung der Verzeichnisidentität und beweist nicht, dass jede historische Sammlung regulär scanbar ist.

Der normale, auf die Testquelle begrenzte RQ-Schnellscan wird vor seinem Quellzugriff angehalten. Eine kontrollierte Katalogtransaktion nimmt denselben kanonischen Lock, danach wird der Scan freigegeben. Die Datenbankbeobachtung verknüpft Scan- und Halterverbindung mit ihren InnoDB-Transaktionen und prüft denselben Primärschlüssel in `catalog_source_locks`; erst dann erfolgt Commit beziehungsweise Rollback. `ZA_UAT` zeigt die Reihenfolge, logische Schlüssel, Zuordnung, physische Root-/Device-/Inode-Identität, IDs, Anzahl und Werte. Providerantworten sind ersetzt, der Scanpfad selbst nicht.

## Beobachtete Ergebnisse

Am Stand `eebbf9db5` mit dieser Fixtureänderung liefen die folgenden isolierten Prüfungen erfolgreich:

- `--inventory`: abgeschlossen, keine Review-Fälle, ein verschachtelter Kandidat `DE - Version`.
- `--collection`, Überschreiben: Scantransaktion 6286 wartete auf Halter 6287; nach Commit blieb ROM 2 mit korrigiertem Namen und neuer logischer Identität erhalten, der alte Schlüssel hatte keine Zeile. Vorher und nachher zwei Zeilen, physische Identität Root 1 / Device 64768 / Inode 1481448 für ROM 2. Scan meldete `inventory_conflict_unresolved`.
- `--collection`, fehlende Zeile: Scantransaktion 6399 wartete auf Halter 6400; nach Commit genau eine Zeile für den Schlüssel, neu ROM 4 mit korrigiertem Namen und physischer Identität Root 2 / Device 64768 / Inode 1481448. Gesamtanzahl stieg von eins auf zwei. Scan meldete `inventory_conflict_unresolved`.
- `--collection-rollback`: Scantransaktion 6286 wartete auf Halter 6287; nach Rollback beendete der Scan mit `completed`. ROM 2, alter Name und Schlüssel, zwei Zeilen sowie physische Identität Root 1 / Device 64768 / Inode 1591778 blieben erhalten.
- `--retry`: natürlicher Retry-Checkpoint für ROM 1, kontrollierter Abbruch des ersten Workers, zweiter Worker `completed` und künstliche französische Beschreibung gespeichert.

Die genannten IDs, Transaktionen und Inodes sind nur Beispiele dieser vergänglichen Testläufe und ändern sich bei Wiederholung. Die Quell-Lock-Digests waren im ersten und dritten Lauf `90abbe34b3526c34b8291191c8fd9e2673e6f44cecd33d5a3699adb99774fafd`, im zweiten `b841a126a46c0a5da718f1c6f347b78424fcc298156d5625789f2affcfabe581`. Kein Testcontainer und keine Fixture bleiben für UAT stehen.

## Übergabe: Umwandlung und Scan

Die begleitende Codex-Sitzung führt die Prüfung im Linux-Checkout aus. Der
Mensch muss keine Befehle selbst eingeben. Die beiden temporären Skripte
`$TMPDIR/za97-conversion-run.sh` und `$TMPDIR/za97-conversion-probe.py` sind für
die Abnahme vorgemerkt. Voraussetzung sind Docker sowie die lokal vorhandenen
Images `postgres:16-alpine` und `pgdp-pgdp-dev:latest`. Aus dem Checkout startet
die Begleitung `bash "$TMPDIR/za97-conversion-run.sh"`. Der Runner erzeugt ein
internes temporäres Netzwerk, eine PostgreSQL-Datenbank und einen App-Container,
migriert das isolierte Schema und entfernt die Ressourcen anschließend. Es werden
nur künstliche Katalogdaten verwendet; NAS und gemeinsamer Katalog bleiben außen vor.

Die erwarteten `PASS`-Meldungen belegen: Der echte Datenbank-Handler
`convert_rom_to_folder` wartet auf den Quell-Lock und verwirft den nach der
Freigabe veränderten Ausgangszustand; ein belegtes Ziel bleibt unverändert;
ein Rollback erhält die alte Identität und ein erneuter Versuch speichert die
neue. Verglichen werden Quellname und Schlüssel vor und nach der Transaktion.
Diese Probe verschiebt keine Dateien und startet keinen echten Scan; sie belegt
nicht die Koordination des Dateisystemfensters mit einem Schnellscan.

Die oben beschriebene separate Scannerprobe
`python3 backend/tools/za_catalog_source_uat.py --collection` verwendet dagegen
den echten begrenzten RQ-Schnellscan und die künstliche Sammeleintrag-Fixture.
Sie demonstriert die beiden Scan-Races gegen eine kontrollierte Katalogtransaktion,
kombiniert aber nicht die Umwandlung mit einem Scan. Die bestehende Lücke bleibt
bei der Abnahme sichtbar; beide Guards bleiben geschlossen.

## Menschliche Abnahme

Neu/geändert: Die Begleitung führt die isolierten Fixture-Befehle aus und zeigt die `ZA_UAT`-Ereignisse. Vergleichen: `before` → `source_lock_wait_observed` → `catalog_committed` → `scan_blocked` → `after`; beim Rollback entsprechend `catalog_rolled_back` und `scan_result` mit `completed`. Identitäten, Namen, IDs und Zeilenzahlen müssen die obigen Eigenschaften erfüllen; die konkreten Zahlen dürfen abweichen. Beide Commit-Fälle und Rollback prüfen.

Nur umgestellt, muss aussehen wie vorher: keine Oberfläche geändert. Die separate Abnahme weiterer Scan- und Retry-Nachweise ist den jeweiligen Wave-Berichten zu entnehmen. Es wird keine Freigabe für Guard-Aktivierung, Merge oder Release vorweggenommen.

## Nachprüfung nach UAT-Befund vom 02.01.2027

Die frühere Diagnose erwartete ausschließlich den logischen Digest. Tatsächlich
kann der physische Digest in der kanonischen Sortierung zuerst liegen. Die
Fixture gibt beide erwarteten Digests sowie angeforderte und gehaltene Schlüssel
und Modi aus und verlangt weiterhin denselben ersten gemeinsamen Schlüssel,
`catalog_source_locks.PRIMARY` und X/X. `--collection` führt ausschließlich die
beiden Commit-Fälle erneut aus. Erwartet werden je Fall `lock_diagnostic`,
`source_lock_wait_observed`, `catalog_committed`, `scan_blocked` mit
`inventory_conflict_unresolved` und `after`. Vorher/Nachher müssen IDs,
Quellzuordnung, Zeilenzahl und Werte wie oben beschrieben zeigen. Die getrennte
Nachprüfung vom 02.01.2027 für `--collection-rollback` bleibt gültig; die
Rollback-Logik wurde nicht geändert. Die begleitende Sitzung führt die Probe aus.

Eine separate isolierte PostgreSQL-Probe prüfte zwei gleichzeitig vorbereitete
ROM-Identitäten sowie die Ablehnung einer während einer beobachteten Sperrwartezeit
geänderten ROM-Zeile. Diese Probe prüft die beteiligten Sperr- und Evidenzfunktionen,
nicht die vollständige Resume-Operation. Kein Browser und keine zusätzliche
Testinstanz für eine Browserprüfung wurden verwendet.
