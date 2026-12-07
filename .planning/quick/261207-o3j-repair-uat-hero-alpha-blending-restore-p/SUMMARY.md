---
quick_id: 261207-o3j
status: complete
date: 2026-12-07
---

# Root-UAT-Restkorrekturen für Hero, Medienimport und Uploadfeedback

## Umsetzung

- Die Hero-Quelle selbst wird nun an Seiten, Oberkante und unten per Alpha-Maske
  ausgeblendet; ein farbiger Vollflächen-Overlay bleibt entfernt.
- Der Medienrefresh veröffentlicht nur die seeded zugelassenen Kandidaten in
  provider-ausgeglichener Reihenfolge. Ein begrenzter Nachrücker wird erst nach
  einer tatsächlichen fehlgeschlagenen Veröffentlichung versucht. `added` wird
  nur nach einer neu persistierten Zeile gemeldet.
- Middleware und Endpoint liefern bei der unveränderten 10-MiB-Grenze denselben
  strukturierten 413-Code. Die Upload-UI ordnet Status 413 sowie
  `media_too_large` der deutschen Größenmeldung zu und behält die konkrete
  Dateifehlermeldung über den Upload hinweg.
- Architekturhinweise dokumentieren Maskierung, Admission/Outcomes und beide
  Upload-Grenzen.

## Verifikation

- `npm run typecheck` in `frontend` — bestanden.
- `npm run build` in `frontend` — bestanden; vorhandene Drittanbieter-/CSS- und
  Chunk-Größenwarnungen blieben unverändert.
- `PYTHONPYCACHEPREFIX=/tmp/za261207-pyc uv run --frozen python -m py_compile …`
  für die drei geänderten Backendmodule — bestanden.
- Keine Testsuite, kein Browser, Docker, Providerabruf oder Medienimport wurde
  gestartet.

## UAT-Übergabe

**Wartet auf Root-UAT; nicht als bestanden behauptet.** Root prüft auf Port 3100
den Hero-Kopf bei 1440x1000 und 390x844 auf echte Durchsicht zum bestehenden
Hintergrund, die Unverändertheit der vorhandenen Diablo-/Cyberpunk-Medien und
Placements, die deutsche 10-MiB-Meldung für die 46.405.442-Byte-WebP sowie einen
normalen automatischen kleinen animierten Hero-Import mit freier Quote an einem
anderen vorhandenen Spiel inklusive Reload.
