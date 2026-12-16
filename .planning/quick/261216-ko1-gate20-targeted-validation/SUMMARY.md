---
quick_id: 261216-ko1
title: Gate20 gezielt validieren
status: complete
date: 2026-12-16
---

# Gate20 gezielt validieren

## Ursache und Korrektur

- Der freigegebene Standarddownload entfernt die Moduswahl bewusst. Drei
  ältere Komponenten-Tests erwarteten weiterhin den eingefrorenen Enhanced-
  Modus; die neuen Verträge prüfen stattdessen die reine Browserübergabe und
  den sichtbaren 409-Manifestfehler. `PcComponents` erhielt dabei eine
  explizite `DownloadManager`-Testdoppelung, sodass die Testdatei keine echte
  Pinia-abhängige Übersicht einbindet.
- Die fünf bereits verwendeten Beschriftungen zum Leeren der Downloadliste
  fehlten in 16 `rom.json`-Locale-Dateien. Alle 18 Locales enthalten jetzt
  denselben Schlüsselumfang mit übersetztem, überprüftem Inhalt. Die
  Hash-Erwartungen wurden erst nach diesem inhaltlichen Abgleich aktualisiert.
  Der kurze, ausdrücklich freigegebene Browserhinweis ist keine
  Markenbehauptung und wurde deshalb aus den `brandedKeys` entfernt.
- Die globale Downloadroute war im Router registriert, fehlte aber in der
  Routeninventur. Sie ist wieder als `Downloads.vue` erfasst. Die
  Storybook-Prüfung akzeptiert nun ausdrücklich dokumentierte Kompositionen
  ohne direkte Grundbausteine, prüft aber weiterhin jeden vorhandenen
  Dokumentationsverweis.
- Die Backend-Sperre war kein Runnerdefekt: Zwei im vorigen gezielten Fix
  absichtlich umbenannte Handler-Tests änderten ihre Kennungen von
  `before_capture` auf `after_evidence_preparation`. Die alten gespeicherten
  Kennungen waren daher nicht erneut zuordenbar. Die drei betroffenen Dateien
  wurden gezielt neu ausgeführt; andere bestätigte Ergebnisse bleiben
  unverändert erhalten.

## Nachweise

- Frontend: 7 gezielte Testdateien, 95 bestanden; `npm run typecheck` grün.
- Locale-Prüfungen: `check_i18n_locales.py` und `check_i18n_sorted.py` grün.
- Backend: Phase34-MariaDB, drei gezielte Download-/Dateisystem-Testdateien,
  159 bestanden, 1 vorhandener Root-spezifischer Skip; Quellimmutabilität und
  automatische Ressourcenbereinigung bestanden. Evidence:
  `/home/d1sk/ki-run/data/jobs/za/261214-67de/tmp/pgdp34-1b27072edd3f4df3876e23d2877d3b91-vqcb98ce/evidence/backend.xml`.
- Scoped `trunk check` für alle 23 geänderten Dateien und `git diff --check`
  sind grün.

Kein vollständiger Regressionstest, kein Browser-Stack und keine Dev-Daten
wurden gestartet oder verändert.
