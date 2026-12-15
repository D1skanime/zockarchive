---
quick_id: 261215-8py
job_id: 261214-67de
status: complete
---

# Doppelte Standarddownload-Mitglieder und Manifestfehler: Summary

Die Detailprojektion einer fertigen Ordnerauslieferung liefert nun nur noch
die neutrale, serverseitige Ordnerinventur. PC-Klassifizierungen wie `base`
und `extra` bleiben Katalogmetadaten, können aber keine identische Quelle mehr
ein zweites Mal in der Standardauswahl oder Übertragung darstellen. Dadurch
sind die ausgewählten Mitglieder IDs genau jener Ordnerinventur, die der
Manifestvertrag bei `whole_folder` autorisiert; der belegte 409-Grund
`manifest member selection is unavailable` wird nicht mehr durch eine fremde
Komponenten-ID ausgelöst.

Der reguläre Windows-Dateiscanner übernimmt `.nfo`-Begleitdateien nun in die
normale Dateiprojektion. Nach dem nächsten normalen Schnellscan stimmen damit
Datei- und Downloadansicht auf sechs Inventareinträge einschließlich
`RELEASE.NFO` überein. Im Dialog stehen die korrekten deutschen Begriffe
„Enthaltene Komponenten“ und „Details“. Ein erneuter HTTP-409 wird sichtbar
als bestehende, konkrete Aufforderung zur erneuten Vorbereitung angezeigt;
der Start wird nicht still verschluckt.

Die erhaltene UAT-Datenbank, das angemeldete Admin-Konto, die Zuordnung und die
schreibgeschützte Quelle blieben unverändert. App, Worker und Proxy wurden
ohne Datenbankänderung gemeinsam aktualisiert, damit der Proxy nicht auf eine
vorherige App-Netzadresse zeigt. Der bestätigte aktuelle UAT-Einstieg ist
`http://127.0.0.1:32777`.

## Nachweise

- `npm run typecheck` erfolgreich.
- `npm run build` erfolgreich. Die bekannten CSS-`deep`, Chunk-Größen- und
  Abhängigkeits-`eval`-Warnungen blieben unverändert.
- Gezielte Python-Syntaxprüfung der beiden Backend-Module erfolgreich.
- Gezielter `trunk check` der fünf geänderten Produkt- und Dokumentationsdateien
  erfolgreich.
- Der reguläre UAT-Heartbeat antwortet auf der genannten Adresse.
- Kein neuer Test, keine Testsuite, keine Browser-Automation und kein
  Fremddienstaufruf.

## Offen für Root-UAT

Der authentifizierte Manifest-zu-Order-zu-nativer-Browserdownload muss von
Root im erhaltenen Konto erneut ausgeführt werden. Die Agentenumgebung besitzt
keine Root-Sitzung; ein Direktzugriff auf Datenbank oder Authentifizierung wäre
eine unzulässige Umgehung. Die vier zuvor bestätigten `/content/`-Downloads
werden ausdrücklich nicht als Nachweis dieses Pfads ausgegeben. Root startet
einen normalen Windows-Schnellscan, öffnet **Game herunterladen**, prüft eine
einzige Gruppe mit sechs Originalen einschließlich `RELEASE.NFO`, wählt nur
`RELEASE.NFO` und startet den nativen Download. Firefox/Chromium-Resume,
globaler Status und responsive Prüfung bleiben offen.
