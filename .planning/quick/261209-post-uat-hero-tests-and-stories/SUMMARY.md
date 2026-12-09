---
quick_id: 261209-post-uat-hero-tests-and-stories
status: complete
date: 2026-12-09
---

# Post-UAT: Hero-Verträge und Stories

## Umsetzung

- Der geschützte Hero-Fokus-Endpunkt deckt nun das vollständige Speichern,
  Zurücksetzen, Request-Validierung sowie Versions- und Medienkonflikte ab.
- `useHeroMedia` prüft Speichern, Zurücksetzen und den Fehlerpfad direkt über
  die gemeinsame Mutation; `useHeroStageGeometry` prüft ungültige Quellen,
  Verhältnis, Viewport-/First-Screen-Deckel und Resize-Eingaben ohne DOM- oder
  Klicksimulation.
- Neue Storybook-Stories dokumentieren die drei in Phase 66 entstandenen
  zusammengesetzten Bausteine: `HeroFocusPreview`, `GameDetailTabRow` und
  `GameDetailSupportColumn`.

## Bausteine und Stories

- Es wurden keine neuen `@v2/lib`-Grundbausteine gebaut. Die bestehenden
  `ZABtn`, `ZASlider`, `ZATabNav`, `ZADivider` und `ZAIcon` bleiben die
  Grundbausteine der neuen Kompositionen.
- `HeroFocusPreview` zeigt gespeicherten/default Fokus, inaktive Achsen,
  Speichern, WebM und fehlende Bearbeitungsrechte. `GameDetailTabRow`
  dokumentiert Reiter samt Nachbarn in der rechten Spalte.
  `GameDetailSupportColumn` dokumentiert Metriken, Spielzeit, verwandte Spiele
  und den leeren Optionaldaten-Zustand.
- Eigenes CSS bleibt bewusst nur bei der akzeptierten fachspezifischen
  Geometrie: enthaltende Hero-Medien/Markierung, rechte Reiterzeile und
  Abstand der Support-Spalte zum Cover. Diese Quick-Aufgabe hat daran keinen
  Produktcode verändert.

## Verifikation

- `python backend/tools/phase34.py backend --timeout 180 tests/endpoints/roms/test_media.py -q` — isolierter, temporärer Phase-34-Lauf erfolgreich; Cleanup und Source-Immutable-Prüfung bestätigt.
- `npm exec vitest run src/v2/components/GameDetails/useHeroMedia.test.ts src/v2/components/GameDetails/useHeroStageGeometry.test.ts` — 7 Tests grün.
- `npm run typecheck` und `npm run build` — grün; die bekannten Vite-CSS-/Chunk-/Abhängigkeitswarnungen blieben ohne Fehler.
- `trunk check` für alle geänderten Test-, Story- und Storybook-Dokumentationsdateien sowie `git diff --check` — grün.

Nur Tests, Storybook-Dateien und GSD-/Storybook-Dokumentation wurden geändert.
Keine Browserautomatisierung, externe Dienste, persistenten Daten, Medien,
Produktdateien, vollständigen Test-Suiten, Merge, Push oder Release verwendet.
