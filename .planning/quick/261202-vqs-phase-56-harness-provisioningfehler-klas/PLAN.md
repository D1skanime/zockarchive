---
quick_id: 261202-vqs
title: Phase-56-Harness-Provisioningfehler klassifizieren und reparieren
status: planned
created: 2026-12-02
---

# Phase-56-Harness-Provisioningfehler klassifizieren und reparieren

## Befund

Der manuelle, ausschließlich temporäre Phase-56-Measurement-Harness erreicht
nach erfolgreichen, wegwerfbaren MariaDB- und PostgreSQL-Migrationen den
Inline-Seeder nicht. Der Receipt meldet nur `provisioning-unknown`; die
konkrete Ausnahme wird von der bisherigen Klassifikation nicht erfasst. Der
Fehler liegt vor dem Produktdownload und ist daher kein Beleg für das
Transferverhalten.

## Plan

1. Die Provisioning-Fehlererfassung auf eine redigierte, deterministische
   Ausnahme-Klasse und einen Seed-Fortschrittsmarker begrenzen. Keine
   Zugangsdaten, Pfade, SQL-Parameter oder Prozessausgaben persistieren.
2. Den tatsächlich erreichten Seed-Schritt gegen die aktuellen ORM- und
   Mapping-Verträge abgleichen und ausschließlich den Harness so korrigieren,
   dass er sein bereits vorgesehenes isoliertes Fixture erzeugt. Keine
   Produktarchitektur, keine Produktionsdaten und keine Downloadlogik ändern.
3. Den Harness gezielt gegen eine neue `$TMPDIR`-Wurzel ausführen, temporäre
   Compose-Ressourcen vollständig bereinigen und den aktuellen, redigierten
   Befund oder Erfolg dokumentieren. Keine Test-Suite und keine Browserprüfung.

## Nachweise

- Der aktuelle reproduzierte Receipt hält `mariadb` und `postgresql` als
  erfolgreiche disposable Migrationen fest, aber Provisioning als fehlgeschlagen.
- Jede erneute Messung verwendet eine frische direkte Unterwurzel von `$TMPDIR`
  und entfernt Root, Container und kurzlebige Volumes im `finally`-Pfad.
- `compileall`, gezieltes Trunk und `git diff --check` bleiben die statischen
  Checks. Das Ergebnis der großen Laufzeitmessung wird nur als aktuell
  ausgeführt dokumentiert, nie aus einem älteren Receipt übernommen.
