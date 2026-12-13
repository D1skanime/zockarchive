---
status: complete
quick_id: 261213-sbg
job_id: 261213-26a4
completed: 2026-12-13
commits:
  - aedd2bf87
  - 0c9ec2a05
---

# Live-UAT-Restfehler: breite Medienkarten und Metadaten-Sammlungen

Provider-Metadatensammlungen werden direkt unter Spielmodi gerendert, während ultrabreite Medienkataloge ihre Spalten begrenzen, damit Karten mit dem Detailrahmen wachsen.

## Umsetzung

- `metadatum.collections` gehört zur Informationsgruppe und nutzt dort weiterhin die vorhandenen verlinkten InfoGrid-Chips.
- Unternehmen und Franchises bleiben zusammen, Benutzer-Sammlungen bleiben unverändert.
- Artwork- und Logo-Kataloge begrenzen bei 2400px vier und bei 3400px fünf Spalten. Hero-Kataloge begrenzen dort drei beziehungsweise vier Spalten.
- Die Architektur beschreibt den begrenzten ultrabreiten Medienkatalogvertrag.

## Verifikation

- `npm run typecheck` bestanden.
- `npm run build` bestanden, mit bestehenden Vite-Warnungen zu Drittanbieter-Code und CSS-Deep-Selektoren.
- Gezielt ausgeführtes `trunk check` bestanden.
- `git diff --check` bestanden.

## Abweichungen

- Keine. Keine Tests, Browserautomation, Container, Provider-Aufrufe oder Datenmutationen wurden ausgeführt.

## Self-Check: PASSED

- PLAN, SUMMARY und die beiden Produkt-Commits sind vorhanden.
