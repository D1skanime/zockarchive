---
id: 261128-s0c
title: Ordner-Quellform im Standarddownload erhalten
status: complete
job_id: 261127-4490
files_modified:
  - backend/handler/download_manifest_delivery.py
  - backend/endpoints/download_manifests.py
  - backend/endpoints/responses/download_manifest_delivery.py
  - backend/tests/endpoints/test_download_manifests.py
  - frontend/src/__generated__/models/DownloadManifestAttachmentSchema.ts
  - frontend/src/v2/composables/useBrowserDownloadQueue/index.ts
  - frontend/src/v2/composables/useBrowserDownloadQueue/index.test.ts
  - docs/FRONTEND_ARCHITECTURE.md
---

# Quick Plan: Ordner-Quellform im Standarddownload erhalten

## Objective

Den UAT-Randfall beheben: Eine einzelne Auswahl aus einer echten Ordnerquelle
muss als ZIP mit ihrem relativen Pfad ausgeliefert werden. Eine echte einzelne
Quellendatei bleibt dagegen eine direkte Originaldatei.

## Tasks

1. Die serverseitig persistierte Folder-Komponentenform als explizite
   `source_kind`-Information am Standard-Delivery-Vertrag serialisieren und
   den erzeugten Frontend-Typ angleichen.
2. Die bestehende Queue allein anhand dieses Backendvertrags steuern: echte
   Einzelquelle direkt, Ordnerquelle oder Mehrfachauswahl als ZIP, leer nicht
   starten.
3. Die bestehenden Endpunkt- und Queue-Tests auf die vier UAT-Fälle erweitern,
   gezielt ausführen sowie Typecheck und scoped Lint dokumentieren.
