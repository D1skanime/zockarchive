---
quick_id: 261203-dev-start-migration-import
title: Dev-Start mit einem Alembic-Kopf und entkoppeltem Evidenzvertrag reparieren
status: complete
completed: 2026-12-03
---

# Dev-Start-Ursachen korrigiert

Die neue leere Merge-Migration `0153_merge_download_and_catalog_heads` verbindet
die vorhandenen Köpfe `0144_rom_scan_version_transitions` und
`0152_download_manifest_block_digests`, ohne eine historische Migration zu
verändern oder Daten zurückzusetzen. Der gemeinsame Blockevidenzvertrag liegt
jetzt in `handler.download_manifest_evidence_contract`; Datenbankmodule
importieren ihn ohne die initialisierende `handler.filesystem`-Paketkette.

Frische Laufzeitprüfung am 03.12.2026: Der vorhandene `pgdp-dev`-Container
startete ohne Datenreset mit dem neuen Code. `alembic heads` und `alembic
current` meldeten beide ausschließlich `0153_merge_download_and_catalog_heads`
als Merge-Head. Der Direktimport von
`tasks.scan_operation_dispatch.reconcile_scan_operations` gelang; der bereits
eingeplante Reconcile-Job wurde danach erfolgreich abgeschlossen. HTTP auf
`127.0.0.1:3100` lieferte für `/` und `/api/heartbeat` jeweils 200, eine
geschützte API-Route erwartungsgemäß 401.

Der zielgerichtete Bytecode-Compile und `trunk check` für die geänderten
Module sind grün. Keine Testsuite wurde gestartet. Browser-UAT und die noch
nicht gemessenen Downloadfälle bleiben offen und werden nicht aus diesem
Startnachweis abgeleitet.
