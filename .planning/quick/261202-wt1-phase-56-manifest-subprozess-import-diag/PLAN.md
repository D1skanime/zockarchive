---
quick_id: 261202-wt1
title: Phase-56 Manifest-Subprozess-Import diagnostizieren
status: complete
created: 2026-12-02
---

# Phase-56 Manifest-Subprozess-Import diagnostizieren

## Befund

Ein vollständiger isolierter Lauf erreichte Provisionierung, ASGI-Start und
Transfer-Limiter, scheiterte dann vor Abschluss des Protokollnachweises in
einem Harness-Subprozess mit einem redigierten Importfehler um
`UniversalPlatformSlug`.

## Plan

1. Die beiden bestehenden Harness-Subprozesse für Manifest-Intervall und
   Ablauf gegen ihre Arbeitsverzeichnisse und Importreihenfolge prüfen, ohne
   Archivtransfer oder neue Fixture-Ausführung. **Ergebnis:** Beide laufen
   mit `cwd=backend` und importierten unmittelbar
   `handler.database.base_handler`; dadurch wird zuerst
   `handler.database.__init__` mit seinem breiten Handler-Import ausgeführt.
2. Nur den Harness korrigieren, falls die App bereits dieselbe
   Importreihenfolge nutzt; keine Downloader- oder Manifest-Architektur
   verändern. **Ergebnis:** Die vorhandene ASGI-Fixture importiert vor
   `main` bereits `handler.metadata`, um denselben Paketzyklus zu vermeiden.
   Beide Subprozesse verwenden jetzt diese gleichwertige, explizite Prelude.
3. Gezielte statische Prüfung ausführen und den vollständigen Harness-Lauf
   für den nachfolgenden sessionbasierten Nachweis offenlassen. **Ergebnis:**
   Kein neuer großer Fixture- oder Volltransferlauf in diesem Quick.
