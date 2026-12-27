---
id: 261226-w5e
status: complete
---

# Schnellaufgabe: Quality-Gate-Basis nach Main-Integration

## Ursache

Der Job startete mit `main_sha` auf `c656145524…`. Nach der ausdrücklich
beauftragten Integration des Schnellscan-Stands wurde `11482bbefa…` als
zweiter Parent des Merge-Commits `1d585db7a…` in den Arbeitsbranch übernommen.
Die Job-Metadaten behielten jedoch den alten erwarteten Main-Snapshot. Das
Gate meldete daher eine Main-Bewegung, obwohl nur der Arbeitsbranch den
aktuellen Main-Stand integriert hatte.

## Umsetzung

- `job.json` bindet die erwartete `main_sha` nun an
  `11482bbefa429ceeaf54955126888f1e1186c53e`.
- Die ursprüngliche `base_sha` des Auftrags bleibt unverändert dokumentiert.
- `main` wurde weder ausgecheckt noch verändert; der Nachweis ist der
  bestehende Merge-Commit mit `11482bbef…` als Parent und als Vorfahr von
  `HEAD`.

## Nachweis

- `git rev-parse main` ergibt `11482bbefa429ceeaf54955126888f1e1186c53e`.
- `git merge-base --is-ancestor 11482bbef… HEAD` bestätigt die Integration.
- Es wurden keine Tests oder Testsuiten gestartet und keine Tests verändert.
