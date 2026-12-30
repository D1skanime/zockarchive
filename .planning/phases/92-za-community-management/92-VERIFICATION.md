---
phase: 92
status: gaps_found
verified: 2026-12-30
---

# Technische Zwischenverifikation

Die technische Umsetzung ist überprüft; die Dev-Übergabe ist noch nicht
abgeschlossen. Die belastbaren kleinen Beobachtungen und
die Abgrenzung des Fable-Reviews stehen in `92-FABLE-REVIEW.md`,
`92-REVIEW-CONTRACTS.md` und den einzelnen Plan-SUMMARY-Dateien. Scoped Trunk,
Frontend-Typecheck und Produktionsbuild waren erfolgreich. Eine menschliche
Browserabnahme, neue Tests und die separat freigabepflichtigen großen Lastläufe
wurden nicht durchgeführt.

## Grenzen und offene Übergabe

- CPU-/RAM-Zielwerte sind keine vom Worker erzwungenen harten Grenzen. Die
  Widerrufsabfrage und ihr Nachaufbau arbeiten in begrenzten Seiten; die
  Lernprojektion sammelt weiterhin die wirksamen Vorschläge einer Plattform im
  Speicher. Kleine Messungen sind dokumentiert, große Kapazitäten nicht belegt.
- Die getrennte Empfängerinstallation und kleine Negativfälle für Rechte,
  Revisionen, Pakete und Widerruf sind belegt; sie ersetzen keine menschliche
  Browser-UAT und keine großen Lastläufe.
- Der zentrale Portainer-Adapter konnte seinen Lock wegen der schreibgeschützten
  Sandbox nicht öffnen. Die Dev-Datenbank enthält keine Kataloggeneration und
  keine Beiträge oder Belege. Synthetische Paketdateien liegen ausschließlich im
  registrierten temporären UAT-Verzeichnis; ein Import in die geschützte
  dauerhafte Datenbank wurde nicht vorgenommen. Die UAT-Datenbasis ist zu klären.

## Bereits beobachtet

Kleine isolierte Beispiele auf MariaDB und PostgreSQL decken unter anderem
Generationswechsel vor und während der Stapelausführung, Rechteentzug,
idempotente Bestätigung und Rücknahme, konkurrierende Feldanlage, gebundene
Manifeste sowie Widerruf, Rollback und einen späteren Snapshot ab. Ein separater
temporärer Empfänger lehnte veränderten Inhalt, falsche Basis und ausgelassenes
Delta ab und behielt eine lokale Korrektur. Die Aussagen gelten nur für die
beschriebenen kleinen Beispiele, nicht für große Datenbestände oder Live-UAT.
