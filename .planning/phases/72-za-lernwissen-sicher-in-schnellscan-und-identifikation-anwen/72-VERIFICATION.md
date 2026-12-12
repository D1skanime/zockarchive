---
phase: 72
status: pre-uat-ready
date: 2026-12-11
uat_url: http://127.0.0.1:3314
---

# Phase 72, technische Vorabverifikation

Diese Verifikation ist keine menschliche Abnahme. Es wurden keine Tests, keine
Browser-Automation und keine externen Metadatenanbieter aufgerufen.

## Isolierte UAT-Umgebung

- Adresse: `http://127.0.0.1:3314`
- Compose-Projekt: `za72-scan-uat-r3`
- Nur jobtemporäre Daten: eigene MariaDB, Valkey, Netzwerk, Volumes, Medien,
  Bibliothek und lokale LaunchBox-XML-Fixture unter
  `phase72-scan-uat/` im Job-TMPDIR.
- Die App verwendet eigene Session- und CSRF-Cookie-Namen. Die vier ZIP-Dateien
  sind entbehrliche Fixtures: exaktes Dibalo, held-out Dibalo, Edition mit
  Serial `AB1234` und Diablo IV.
- Die lokale LaunchBox-Fixture enthält Dibalo 3 sowie Diablo II und Diablo IV
  als feste Gegenkandidaten. Für die Abnahme nur diesen lokalen Anbieter
  auswählen. Es gab durch den Agenten keinen Anbieterabruf.

Die genaue Keep-Datei liegt am vorgeschriebenen Ort
`/home/d1sk/ki-run/data/jobs/za/261211-d13c/tmp/ki-uat-keep.txt` und enthält
nur `compose za72-scan-uat-r3` sowie `path phase72-scan-uat`. Der echte
`ki.dockertrack.read_uat_keep` und ein Cleanup-Dry-Run wurden ausgeführt. Sie
behalten das Compose-Projekt und den Fixture-Pfad. Ein vorangegangener,
fehlkonfigurierter Versuch wurde vollständig als eigene temporäre Ressource
bereinigt, bevor die finale Instanz registriert wurde.

## Ausgeführte technische Nachweise

| Nachweis | Ergebnis |
| --- | --- |
| `compileall` für alle Phase-72-Lern-, Scan-, Migrations- und Messmodule | grün |
| Scoped `trunk check` für 15 betroffene Python- und Dokumentationsdateien | grün, Migration ist für Trunk-mypy bewusst ignoriert |
| `npm --prefix frontend run typecheck` | grün |
| `npm --prefix frontend run build` | grün |
| Statische Migration/Modell-Prüfung | grün: Version, Projektionstabellen, Lookup-Indizes und Cascade-Beziehungen stimmen überein |
| Isolierte Messung `phase72_learning_measurement.py` | grün: 100.000 synthetische Einträge, Kandidatengrenze 24, exakt `igdb:300`, held-out Vorschlag, Fortsetzungs-Kontrast offen, null Anbieteraufrufe |
| Loopback-Heartbeat der finalen UAT-Instanz | HTTP 200 |

Der Produktionsbuild meldet vorhandene Lightning-CSS-`deep`-Hinweise,
Paket-`eval`-Hinweise und große Chunks. Der Build endet dennoch erfolgreich;
die Hinweise stammen nicht aus dieser Phase und wurden nicht verändert.

## Architektur- und Sicherheitsabgleich

`docs/BACKEND_ARCHITECTURE.md` beschreibt jetzt den gemeinsamen kanonischen
Originalkontext, die versionierte, plattformlokale Kandidatenprojektion, die
Grenze von 24 Kandidaten, die Ergebnisse exakt/Vorschlag/offen und die
Provider- und Medienhoheit. Der Schnellscan liest das Wissen vor seinem
normalen Provider-Fallback. Eine exakte Entscheidung wird erst nach passender
Provider-ID-Antwort angewendet; ein Vorschlag ist nur ein anbieterlokaler
Suchhinweis. Automatische Ergebnisse und unbekannte vorhandene IDs sind keine
Trainingslabels. Medien bleiben durch die vorhandenen Providerquoten,
Unterdrückungen und Eigentumsregeln begrenzt.

## UAT-Hinweise für den Menschen

### Neu/geändert

1. Unter `http://127.0.0.1:3314` ein neues normales Testkonto anlegen und nur
   die jobtemporäre Windows-Bibliothek scannen.
2. In der UI bewusst lokale LaunchBox-Kandidaten für mindestens zwei getrennte
   Dibalo-Quellkontexte bestätigen. Danach den frischen
   `Dibalo.3.ripper.of.soul.heldout.zip`-Fall schnellscannen: der neue Fall darf
   nur als nachvollziehbarer Vorschlag erscheinen, nie als still zugewiesenes
   Spiel.
3. Einen zuvor identischen, bestätigten Quellkontext erneut schnellscannen:
   exakte Wiedererkennung darf nur im selben Plattform- und Quellenkontext
   erfolgen.
4. `Dibalo.II.edition.serial-AB1234.zip`, Diablo II, Diablo IV und eine andere
   Plattform gegeneinander prüfen: keine Verwechslung von Fortsetzung, Edition,
   Plattform oder Serial. Bei Konflikt, Mehrdeutigkeit oder fehlendem
   Providerbeleg muss das Ergebnis offen bleiben.
5. Einen Fall ohne lokalen Providerbeleg ausführen: keine Fremdmetadaten und
   keine Fremdmedien übernehmen.
6. Den gleichen Schnellscan wiederholen: kein neues Lernlabel und kein
   zusätzlicher Medienabruf. Bei einem neuen oder unvollständigen Spiel gelten
   weiter höchstens zehn Medien je Kategorie; ein vollständiges Spiel bekommt
   keinen Lern-bedingten Bildersweep.
7. Nach mehreren Bestätigungen in der UI unmatchen/widerrufen und anschließend
   erneut scannen. Alle wirksamen Labels dieses ROM-Kontexts müssen fehlen,
   während andere ROMs und Plattformen unverändert bleiben.
8. Beim manuellen Suchen den Suchtext ändern und bestätigen: trainiert wird
   weiterhin nur der ursprüngliche Dateikontext, nicht der bearbeitete Suchtext.

### Nur umgestellt, muss aussehen wie vorher

- Keine sichtbare Oberfläche wurde in Phase 72 umgestaltet. Geprüft werden nur
  die vorhandenen manuellen Metadaten- und Schnellscan-Abläufe auf Desktop und
  Mobil; es sind keine Main-gegen-Branch-Bildpaare erforderlich.

## Grenzen und Folgearbeit

Die menschliche Browser-UAT steht noch aus. Nach ausdrücklicher Freigabe führt
ein separater ki-run-Auftrag passende Logik-, Integrations- und Regressionstests
aus. Diese Vorabverifikation behauptet weder eine menschliche Annahme noch eine
pauschale Produktionsqualität oder Latenz.
