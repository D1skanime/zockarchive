---
quick_id: 261202-w19
status: complete
date: 2026-12-02
---

# Phase-56-Harness-Provisioning unbekannten Seed-Abbruch diagnostizieren

## Ergebnis

Der Harness gibt für jeden Seed-Schritt einen kontrollierten, nicht-sensitiven
Marker aus und kann gezielt nach erfolgreicher Provisionierung anhalten. Ein
frischer, abgeschnittener Lauf bestätigte Provisionierung, beide disposable
Migrationen und Cleanup, ohne den ZIP-Transfer zu starten.

## Umsetzung

- Ergänzt wurden Marker für Inventar, User, Platform, StorageRoot, Mapping und
  den aufgebauten Component, neben den bestehenden Import-, Engine-,
  Transaction-, Principal-, ROM- und Abschlussmarkern.
- `--stop-after-provisioning` beendet den manuellen Harness nach dem
  erfolgreichen Seed. Der Modus ist nur für Diagnose und Ressourcenprüfung;
  er ist kein ZIP-/HTTP-/Browsernachweis.
- Fehlerreceipts bleiben auf Ausnahmeklasse, Prozessstatus und letzten Marker
  begrenzt. Es werden weder Prozessdetails noch Pfade, SQL-Parameter,
  Zugangsdaten oder Token gespeichert.

## Frischer Nachweis

- Isolierter Lauf: MariaDB- und PostgreSQL-Migration je
  `fresh-0150-upgrade-downgrade-1-and-heads-upgrade: pass`.
- Isolierter Lauf: `provisioning: pass`,
  `measurement: stopped-after-provisioning`.
- Cleanup: `root and compose volumes removed`; der externe temporäre Receipt
  wurde anschließend entfernt.
- `trunk check backend/tools/measure_deterministic_zip64_delivery.py` und
  `git diff --check`: grün.

Der vollständige >4-GiB-Transferlauf wurde in diesem Quick absichtlich nicht
gestartet und bleibt ein frischer, separater Nachweis.
