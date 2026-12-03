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

RQ-Reconcile-Importursachen werden dadurch mit derselben Entkopplung vermieden.
Browser-UAT und nicht gemessene Downloadfälle bleiben offen.
