---
quick_id: 261202-vy0
status: complete
date: 2026-12-02
---

# Phase-56-Harness-Initialisierungsimport fs_platform_handler reparieren

## Ergebnis

Der Seeder registriert den vollständigen ORM-Modellgraphen jetzt direkt und
importiert keine ASGI-Anwendung mehr. Damit kann die isolierte Fixture-
Provisionierung weder Router noch `fs_platform_handler` während ihrer
Modellinitialisierung laden.

## Befund und Korrektur

- Der vorherige Quick ersetzte einen unvollständigen Modellimport durch
  `main.app`. Dieser Import ist zu breit: die ASGI-Startkette lädt Router und
  Filesystem-Handler und erreichte im frischen Harness den redigierten
  `importerror-fs_platform_handler`.
- Ein isolierter Mapper-Check bestätigte die notwendige Importreihenfolge:
  zuerst `models.rom`, danach die restlichen registrierten ORM-Module. Das
  erste `User`-Objekt lässt sich damit erzeugen.
- Der Inline-Seeder verwendet nun genau diese Modellregistrierung, ohne ASGI,
  Datenbankmigrationen, Downloadpfad oder Produktmodule zu ändern.

## Verifikation

- Isolierter Modellgraph-/Mapper-Check: erfolgreich bis `seed-user-ready`.
- `trunk check backend/tools/measure_deterministic_zip64_delivery.py`: grün.
- `git diff --check`: grün.
- Kein erneuter >4-GiB-Lauf in diesem Quick. Er folgt einmal frisch nach den
  abgeschlossenen Provisioning-Initialisierungsfixes.
