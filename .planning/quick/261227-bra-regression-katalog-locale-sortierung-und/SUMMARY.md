---
id: 261227-bra
status: complete
---

# Regression, Katalog-Locale-Sortierung und Identitätsdigests korrigieren

## Ursache

Die drei neuen Übersetzungsschlüssel für offizielle Katalogpakete waren in
allen 18 `settings.json`-Dateien vorhanden, aber hinter
`metadata-catalog-import-status` einsortiert. Das verletzte die globale
alphabetische Locale-Regel. Die festen Settings-Digests des bestehenden
Produktidentitätstests beschrieben deshalb den Stand vor den neuen Schlüsseln.

## Umsetzung

- Die 18 betroffenen `settings.json`-Dateien mit dem vorhandenen Sortierer
  kanonisch geordnet, ohne Übersetzungen oder Schlüssel zu verändern.
- Die 18 festen Settings-Digests auf genau diese kanonischen Inhalte
  aktualisiert. Der Test vergleicht weiterhin jeden vollständigen,
  normalisierten Locale-Inhalt als SHA-256-Digest und wurde nicht gelockert.

## Nachweise

- `python3 src/locales/check_i18n_locales.py` bestanden.
- `python3 src/locales/check_i18n_sorted.py` bestanden.
- `npm run test -- --run src/v2/config/project-locales.test.ts src/v2/composables/useManualDescription/provenance.locales-parity.test.ts` bestanden: 2 Dateien, 65 Tests.
- `trunk fmt` und `trunk check` für die geänderten Locale- und Testdateien bestanden.
- Keine vollständige Testsuite gestartet.
