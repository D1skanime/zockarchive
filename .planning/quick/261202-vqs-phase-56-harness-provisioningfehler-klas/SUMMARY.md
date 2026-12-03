---
quick_id: 261202-vqs
status: complete
date: 2026-12-02
---

# Phase-56-Harness-Provisioningfehler klassifizieren und reparieren

## Ergebnis

Der isolierte Harness registriert vor dem Inline-Seeder jetzt denselben
vollständigen ASGI-Modellgraphen wie der danach gestartete Testdienst. Damit
konfiguriert SQLAlchemy die Beziehungen nicht mehr gegen einen nur teilweise
importierten Modell-Registry. Der Fix betrifft ausschließlich
`backend/tools/measure_deterministic_zip64_delivery.py`.

## Ursache und Umsetzung

- Eine frische Messung erreichte nach erfolgreichen wegwerfbaren MariaDB- und
  PostgreSQL-Migrationen den Provisioner und meldete zunächst nur
  `provisioning-unknown`.
- Die redigierte Fehlerklassifikation zeigte `InvalidRequestError` nach
  `seed-transaction-ready`. Eine isolierte ORM-Analyse bestätigte die erste
  fehlende Beziehung als `DownloadArchiveSet`, weil der Seeder nicht den
  vollständigen Modellgraphen geladen hatte.
- Der Seeder importiert daher `main.app` vor der ersten ORM-Instanziierung.
  Diese Initialisierung registriert alle Anwendungsmodelle, ohne eine zweite
  Datenquelle oder eine Produktänderung einzuführen.
- Fehlerreceipts behalten nur Ausnahme-Klasse, Prozessstatus und
  Fortschrittsmarker. Sie enthalten keine Zugangsdaten, Pfade, SQL-Parameter
  oder Prozessausgaben.

## Verifikation

- `trunk check backend/tools/measure_deterministic_zip64_delivery.py`: grün.
- `git diff --check`: grün.
- Der vorangehende Lauf räumte seine temporäre Root, Compose-Container und
  kurzlebigen Volumes vollständig auf.
- Die vollständige >4-GiB-Transfermessung wird nach diesem schmalen
  Provisioning-Fix einmal frisch ausgeführt. Sie ist in diesem Quick nicht als
  Erfolg behauptet.
