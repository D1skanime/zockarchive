---
phase: 92
status: passed
verified: 2026-12-30
---

# Technische Verifikation

Die technische Umsetzung und die reproduzierbare isolierte Übergabe sind überprüft;
die Bereitstellung und menschliche Live-UAT übernimmt Root. Die belastbaren kleinen Beobachtungen und
die Abgrenzung des Fable-Reviews stehen in `92-FABLE-REVIEW.md`,
`92-REVIEW-CONTRACTS.md` und den einzelnen Plan-SUMMARY-Dateien. Scoped Trunk,
Frontend-Typecheck und Produktionsbuild waren erfolgreich. Eine menschliche
Browserabnahme, neue Tests und die separat freigabepflichtigen großen Lastläufe
wurden nicht durchgeführt.

## Grenzen und Übergabe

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
  dauerhafte Datenbank wurde nicht vorgenommen. Der Mensch hat eine isolierte
  Datenbasis vorgegeben; Root übernimmt die Bereitstellung.

## Bereits beobachtet

Kleine isolierte Beispiele auf MariaDB und PostgreSQL decken unter anderem
Generationswechsel vor und während der Stapelausführung, Rechteentzug,
idempotente Bestätigung und Rücknahme, konkurrierende Feldanlage, gebundene
Manifeste sowie Widerruf, Rollback und einen späteren Snapshot ab. Ein separater
temporärer Empfänger lehnte veränderten Inhalt, falsche Basis und ausgelassenes
Delta ab und behielt eine lokale Korrektur. Die Aussagen gelten nur für die
beschriebenen kleinen Beispiele, nicht für große Datenbestände oder Live-UAT.

Der wiederholbare Sender-/Empfängerlauf mit den erhaltenen UAT-Beispielen
bestand am 30.12.2026: gültiger Import und Reimport, Ablehnung von veränderter
Datei, falscher Basis und ausgelassenem Delta, ausstehender Index und Backfill,
Rollback mit lokalem Eintrag und unabhängigem Beleg sowie sechs anonyme 401.
Der Sender verwendet SQLite im Speicher; der Empfänger eine eigene temporäre
MariaDB und Redis. Die Anleitung steht in `92-UAT-HANDOFF.md`.
