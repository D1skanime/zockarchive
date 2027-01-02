---
phase: 96-za-katalogschutz-paket-2-spieleintr-ge-scan-quellen-und-inse
plan: "03"
subsystem: catalog-scan
tags: [isolated-uat, source-fence, mariadb]
requires: ["96-01", "96-02"]
provides: ["reproducible isolated physical-source race evidence"]
affects: ["catalog-source-uat"]
tech-stack:
  added: []
  patterns: ["RQ scan and database-observed lock ordering"]
key-files:
  modified:
    - backend/tools/za_catalog_source_uat.py
    - backend/tools/za_catalog_source_uat_scenario.py
    - .planning/phases/96-za-katalogschutz-paket-2-spieleintr-ge-scan-quellen-und-inse/96-UAT-HANDOFF.md
key-decisions:
  - "Use a fully resolved M3U group to obtain a legitimately admitted nested directory candidate without bypassing overlap protection."
completed: 2027-01-02
---

# Phase 96 Plan 03: isolierte Katalog-Races

Die wiederholbare Fixture demonstriert reale RQ-Schnellscans mit physischer Verzeichnisidentität bei konkurrierender Katalogänderung, Neuanlage und Rollback. Sie verwendet ausschließlich isolierte Testressourcen und blockierte beziehungsweise ersetzte Providerzugriffe.

## Ergebnisse

Der reguläre Inventarlauf klassifizierte die vollständig aufgelöste M3U-Gruppe als einen verschachtelten Kandidaten. Beide Commit-Races beobachteten den spezifischen InnoDB-Lock zwischen den identifizierten Transaktionen; nach Freigabe meldete der Scan einen Konflikt und bewahrte den korrigierten Eintrag beziehungsweise die einzige neue Zeile. Beim Rollback blieb der ursprüngliche Eintrag erhalten und der Scan endete mit `completed`. Der Handoff dokumentiert konkrete Ereignisse, IDs, physische Identitäten und die sichere Wiederholung. Die nachträglich ergänzten expliziten Assertions entsprechen den ausgegebenen Beobachtungen; die ursprünglichen Prüfläufe selbst prüften bereits die logischen Endzustände.

`trunk check` für beide Fixture-Dateien und Python-Kompilierung bestanden; keine Browserprüfung oder Vollsuite. Unabhängiger paralleler Scan und Retry gehören zur parallelen Plan-02-Arbeit und sind durch diese Fixture nicht nachgewiesen. Keine Guards geöffnet.

## Abweichungen

[Rule 3] Die ursprüngliche Fixture lieferte drei unabhängige Kandidaten und wurde deshalb rechtmäßig als historischer Überlappungskonflikt abgewiesen. Eine vollständig referenzierte synthetische M3U erzeugt regulär eine zusammengehörige Gruppe; weder Klassifikation noch Guard wurden ersetzt.

## Self-Check: PASSED

Fixture-Dateien und Handoff vorhanden; Testergebnisse und Umfang anhand der beobachteten Ereignisse dokumentiert.
