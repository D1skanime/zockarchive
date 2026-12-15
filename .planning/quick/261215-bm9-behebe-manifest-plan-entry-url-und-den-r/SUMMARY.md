---
quick_id: 261215-bm9
job_id: 261214-67de
status: complete
---

# Manifest-URL und Windows-NFO-Bestandsabgleich: Summary

Die Standard-Planeinträge werden weiterhin auf die echte native Mitgliederroute
`/api/download-manifests/{manifest}/files/{member}` serialisiert. Das
Antwortschema akzeptiert jetzt genau diese Route sowie die tatsächlich vorhandene
Transfer-Part-Route mit dem erforderlichen `if_match`-Parameter. Es ist keine
Lockerung auf beliebige URLs: beide Formen bleiben an den API-Pfad und UUIDs
gebunden. Damit kann die NFO-Manifesterstellung ihre gültige Antwort wieder
serialisieren, anstatt mit dem früheren Schemafehler HTTP 500 zu liefern.

Der Windows-Quick-Scan trägt nun eine neue File-Projektionsrevision in seinem
Mapping-gebundenen Fingerabdruck. Ein unveränderter Bestand mit einer alten
Baseline wird deshalb einmal durch den bestehenden, schreibgeschützten
Reconciliationpfad geführt. Danach kann `RELEASE.NFO` als bereits regulär
gescannte Datei auch im Dateien-Reiter erscheinen. Es gibt weder einen
SQL-Eingriff noch eine Änderung der Quelldateien. Die beobachteten
`MissingStorageTargetError`/`mkdir denied`-Meldungen stammen aus dem Versuch,
eine allgemeine Bibliotheksstruktur auf einer absichtlich externen,
schreibgeschützten Quelle zu erzeugen. Der erfolgreiche mapping-gebundene Scan
und die vollständige Komponenten-Inventur benötigen diese Schreiboperation
nicht, daher wurde die Schutzgrenze nicht verändert.

Die zuvor separate UAT `za75-download-261214-67de` wurde nicht neu aufgebaut.
Ihre zugehörigen Container, Volumes und Netzwerke waren nach dem kontrollierten
Stopp bereits vollständig entfernt. Auch der zugehörige synthetische
Quellpfad und sein Keep-Marker waren nicht mehr vorhanden. Erhaltene
Auftragsprotokolle bleiben außerhalb dieses temporären Pfads bestehen. Die
weitere UAT läuft ausschließlich auf dem normalen Dev-Stack `pgdp` unter
`http://127.0.0.1:3100`.

## Nachweise

- Gezielte Python-Syntaxprüfung der beiden geänderten Backendmodule erfolgreich.
- Das laufende normale Dev-OpenAPI-Dokument akzeptiert im echten
  Antwortmodell sowohl die native Mitgliederroute als auch die
  Transfer-Part-Route.
- Der normale Dev-Heartbeat antwortet über `http://127.0.0.1:3100/api/heartbeat`.
- Gezielter `trunk check` der drei geänderten Dateien erfolgreich.
- Kein neuer Test, keine Testsuite, keine Datenbankmanipulation, keine
  Browserautomation und kein Fremddienstaufruf.

## Offen für Root-UAT

Der Root-Browser bleibt der alleinige Ort für den authentifizierten
Manifest-zu-Order-zu-nativen-Download. Die Agentenumgebung darf nach der
verbindlichen Projektregel weder eine Browser-UAT noch eine Auth-/DB-Umgehung
ausführen. Root startet im normalen Dev einen Windows-Schnellscan, damit der
neue Fingerabdruck den vorhandenen Bestand einmal reconciliert. Anschließend
prüft Root im Dateien-Reiter `RELEASE.NFO`, lädt erst die kleine NFO und dann
die kleine Original-ISO über **Game herunterladen** und vergleicht Größe und
SHA256 mit dem bestehenden Fixture-Manifest. Die zuvor bestätigten
`/content/`-Downloads werden nicht als Nachweis dieses neuen Pfads ausgegeben.
