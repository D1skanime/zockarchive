---
id: 261128-s0c
status: complete
job_id: 261127-4490
---

# Summary: Ordner-Quellform im Standarddownload erhalten

## Cause

Die Nachbesserung `c48e4fa4a` entschied einen Standarddownload allein anhand
der Anzahl ausgewählter Manifest-Mitglieder. Damit erhielt auch eine einzelne
verschachtelte Datei aus einer echten Ordnerquelle die Rohdatei-Auslieferung
und verlor ihren relativen Zielpfad.

## Implementation

- `standard_delivery.source_kind` wird nun vom Backend aus der persistierten
  neutralen Manifest-Komponente abgeleitet: `single-file-download` ist eine
  echte Dateiquelle, jedes andere Folder-Inventar eine Ordnerquelle.
- Die generierte Frontend-Type enthält den neuen Vertrag.
- Die Browser-Queue liefert eine einzelne echte Datei direkt aus; sie verwendet
  das vorhandene ZIP für jede Ordnerquelle – auch bei nur einer Auswahl – und
  weiterhin bei mehreren Mitgliedern. Ein leeres Manifest startet nichts.
- Die Architektur-Dokumentation erklärt die Quellformentscheidung; weder
  Plattformname noch Dateiendung noch Auswahlanzahl werden als Quelle geraten.

## Verification

- Isolierter tokengebundener Phase-34-Backendlauf:
  `tests/endpoints/test_download_manifests.py` – 42 bestanden.
- `src/v2/composables/useBrowserDownloadQueue/index.test.ts` – 16 bestanden.
- `npm run typecheck` bestanden.
- Scoped Trunk-Prüfung ohne neue Befunde (zwei bestehende Befunde).
- Keine Vollsuite ausgeführt. Der frühere >4-GB-Mehrdatei-ZIP-Nachweis wurde
  nicht erneut erzeugt.

## Browser

Die lokale Firefox-Prüfung ist in dieser Sandbox weiterhin nicht ausführbar:
das Host-Playwright hat kein Firefox-Binary, während die autorisierte
Phase-52-Ordner-UI nur für den bereits nachgewiesenen >4-GB-Quellbestand
aktiviert wird. Ein erneutes Anlegen dieses Bestands ist ausdrücklich nicht
zulässig. Die korrigierte sichtbare Auswahlentscheidung ist deshalb nicht als
neuer Browsernachweis behauptet; die direkten Queue- und isolierten
Endpunkttests decken den Vertrag ab.
