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
- Ein Description-Retry darf einen ROM nur mit einem gespeicherten Spielergebnis
  derselben Operation, desselben Pfads und derselben ROM-ID und Inkarnation
  verwenden. Die aus dem aktuellen Katalog rekonstruierte Inventar-ID allein
  belegt keine Herkunft.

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
- Isolierte MariaDB: Ein künstlich auf Non-Folder-Bindung gesetzter echter
  RQ-Worker schloss einen Scan ohne konkurrierende Änderung ab und verweigerte
  nach synchronisierter Zeilenänderung die veraltete Veröffentlichung. Die
  äußere Folder-Bindung war nur im temporären Harness entfernt.
- Isolierte MariaDB: Der gespeicherte Retry-Herkunftsnachweis akzeptierte den
  eigenen Neueintrag und verweigerte fremde ID, fremde Inkarnation, anderen Pfad
  sowie alte Checkpoints ohne Inkarnation. Die vorhandene Description-Identitäts-
  integration nach echtem Merge und der normale RQ-Quick-Scan bestanden.
- Isolierte MariaDB: Ein temporär auf Non-Folder-Bindung gesetzter echter
  RQ-Worker ordnete eine fehlende ROM-ID der Testdatei zu und schloss den Scan
  ab. Der Hash-Treffer und die Folder-Abwesenheit waren in der Harness vorgegeben.
- Isolierte MariaDB: Der echte Retry-Koordinator übernahm eine erfundene Provider-
  antwort und veröffentlichte sie durch den echten Description-Schreibpfad in
  der Datenbank. Die Guard-Bindung wurde durch die temporäre Harness simuliert;
  der gespeicherte Herkunftsnachweis wurde dabei geprüft.
- Isolierte MariaDB: Der echte Wiederanlauf las ein gespeichertes Pending-Item;
  ein passender Inkarnationstoken erreichte die Retry-Inspektion, ein fremder
  Token wurde vorher abgewiesen. Mapping- und Dateizugriffe waren simuliert.
- Isolierte MariaDB/Redis: Ein echter RQ-Abbruch und Wiederanlauf in einem
  neuen Worker stellte die Folder-Guard-Bindung wieder her und schrieb die
  Beschreibung über den echten Retry-Pfad. Der ausstehende Checkpoint und der
  wiederentdeckte Kandidat wurden für die Probe gezielt vorbereitet; der
  Provider war eine feste Attrappe.
- Die Probe zur tatsächlichen Checkpoint-Aufzeichnung bestätigte separat, dass
  ein vorgemerktes Description-Retry samt ROM-Inkarnation gespeichert wird.
- Isolierte MariaDB: Bei gehaltener Quellenumbenennung A mit gespeicherter
  physischer Root-Identität committe Quelle B über die echte
  `checked_scan_write`- und Folder-Guard-Transaktion auf derselben Plattform
  und demselben Root. Ein Beobachter sah B vor dem Rollback von A. Dies ist
  eine Transaktionsprobe, kein vollständiger paralleler Schnellscan.
- Isolierte MariaDB: Wiederverwendung abgeschlossener Folder-Ergebnisse
  akzeptierte den passenden Inkarnationstoken und wies einen fehlenden sowie
  einen abweichenden Token unter der Quellsperre ab.
- Python 3.13 `compileall` für Backend-Handler, Datenbank-Dekorator und geänderte
  Scan-Endpunkte sowie gezielte Black- und isort-Prüfungen bestanden.

## Offene Nachweise

- Ein kompletter Quick-Scan auf Quelle B während einer laufenden Korrektur von
  Quelle A wurde nicht bestanden. Der einmalige Nachlauf endete mit einer
  gefilterten Assertion ohne erhaltenen Rohbericht; Zeitlimit- und
  Auswertungsursache sind nicht abschließend trennbar. Kein weiterer Nachlauf.
- Die Erzeugung des Retry-Kandidaten beim ersten Scan wurde nicht zusammen mit
  dem anschließenden RQ-Prozessneustart in einem einzigen Lauf nachgewiesen;
  beide Teile wurden getrennt mit vorbereiteten Daten geprüft.
- Bei einer früheren isolierten Probe versuchte ScreenScraper einmal eine
  Namensauflösung; diese scheiterte, es kam keine Dienstantwort. Danach wurden
  Provider-Aufrufe fest durch Attrappen ersetzt und externe DNS-Namen gesperrt.
- Der technische Abschlussbericht, Wave-2-Gate und die vollständige
  Writer-Abdeckung sind weiterhin offen. Diese Datei ist keine SUMMARY oder
  VERIFICATION und ersetzt keine menschliche Abnahme.
