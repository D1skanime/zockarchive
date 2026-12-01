---
quick_id: 261201-lcv
title: Regressionstest-Seams nach ROM- und Scan-Refactor aktualisieren
status: complete
completed: 2026-12-01
commit: e73013d48
---

# Regressionstest-Seams nach ROM- und Scan-Refactor aktualisieren

## Ursache

`ScanPlatformRow` verwendet für die kanonische Cover-Auflösung inzwischen
`useCoverArt`. Die beiden isolierten Komponenten-Testdateien stellten weder den
von `useUISettings` benötigten Pinia-Kontext noch den reaktiven
`supportsWebp`-Wert des WebP-Composables bereit. Der Backend-Vertragstest las
nach der Response-Schema-Aufteilung die reine Kompatibilitäts-Fassade statt
`rom_detail.py`.

## Umsetzung

- `PcSubfolderScanDialog.test.ts` und `ScanPlatform.test.ts` initialisieren vor
  jedem Test einen frischen Pinia-Kontext und mocken den vollständigen,
  reaktiven WebP-Vertrag.
- `test_rom_media.py` liest die Owned-Media-Felder aus `rom_detail.py` und
  prüft zusätzlich den erhaltenen `DetailedRomSchema`-Re-Export aus `rom.py`.
- Es wurden nur Testdateien geändert. Assertions, Produktcode und öffentliche
  Laufzeitverträge blieben unverändert.

## Verifikation

- `frontend: npx vitest run src/v2/components/Scan/PcSubfolderScanDialog.test.ts src/v2/components/Scan/ScanPlatform.test.ts` , 18 passed.
- `backend: python3 backend/tools/phase34.py backend --dialect mariadb tests/handler/database/test_rom_media.py::test_detailed_rom_contract_loads_owned_catalog_before_any_legacy_refresh -q` , 1 passed in einem isolierten Runner.
- `trunk fmt` und `trunk check` auf den drei geänderten Testdateien, grün.
- `frontend: npm run typecheck`, grün.

Der erste direkte Backend-Aufruf wurde korrekt durch den Zielschutz abgewiesen;
die anschließende, vorgesehene isolierte Phase-34-Ausführung war grün.
