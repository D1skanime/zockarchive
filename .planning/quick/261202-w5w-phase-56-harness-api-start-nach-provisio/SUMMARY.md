---
quick_id: 261202-w5w
status: complete
date: 2026-12-02
---

# Phase-56-Harness API-Start nach Provisionierung klassifizieren

## Ergebnis

Der Harness trennt Provisionierung, ASGI-Start und Transfer-Limiter jetzt
explizit. Ein frischer isolierter Lauf erreichte alle drei Stufen und hielt
vor dem ZIP-Transfer an.

## Ursache und Korrektur

- Der vorherige Receipt `provisioning-unknown` lag nach erfolgreichem Seed,
  weil der Harness die Stage vor `start_api` nicht wechselte.
- Die redigierte ASGI-Diagnose zeigte
  `api-start-import-fs_platform_handler`. Die Reihenfolge
  `main -> startup -> handler.database -> handler.filesystem ->
  handler.metadata` traf auf den Import von `fs_platform_handler`, während
  das Filesystem-Paket noch initialisiert wurde.
- Die fixture-lokale ASGI-Factory initialisiert `handler.metadata` vor
  `main`. Das löst nur die Harness-spezifische Importreihenfolge und ändert
  weder Produkt-Router noch Downloadarchitektur.
- `--stop-after-api-start` hält nach erfolgreicher Factory-Installation und
  Transfer-Limiter-Prüfung an. Er ist kein Download- oder Browsernachweis.

## Frischer Nachweis

- Disposable MariaDB- und PostgreSQL-Migrationen: jeweils pass.
- `provisioning: pass`, `api_start: pass`, `transfer_limit: pass` und
  `measurement: stopped-after-api-start`.
- Cleanup: Root und Compose-Volumes entfernt; externer temporärer Receipt
  anschließend gelöscht.
- Gezielter Trunk-Check und `git diff --check`: grün.

Der vollständige >4-GiB-Transfer blieb bewusst ausstehend und muss danach
frisch erfolgen.
