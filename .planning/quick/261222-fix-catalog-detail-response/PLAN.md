---
job_id: 261221-5ec6
phase_dir: .planning/phases/83-za-catalog-developer-seed-cleanup-and-realistic-root-uat-fix
status: complete
---

# Katalogprojektion in der Spieldetail-Response reparieren

## Befund

Die lokale Linksteuerung ist sichtbar und der Backend-Resolver liefert fuer ROM 24
den aktiven Katalogtext. Die echte Detailansicht erhaelt bzw. verwendet diese
lokalisierte Projektion jedoch nicht durchgaengig und faellt auf Providertexte
zurueck.

## Umsetzung

1. Detail-Response und das erzeugte Frontend-Modell gegen die laufende
   Katalogprojektion abgleichen, ohne lokale Overrides oder Providerwerte zu
   veraendern.
2. Den fehlenden Response-/Locale-Uebergang minimal korrigieren, so dass
   lokal > Katalog > Provider in Uebersicht und Editor gilt.
3. Zielgerichtet Typecheck sowie Backend-Compile/Lint ausfuehren und die
   tatsaechlichen Ergebnisse dokumentieren. Root prueft die Browser-UAT.
