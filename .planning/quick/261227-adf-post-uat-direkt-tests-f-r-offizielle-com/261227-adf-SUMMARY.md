---
id: 261227-adf
status: complete
---

# Post-UAT Direkt-Tests für offizielle Community-Paketfreigabe

## Umsetzung

- Neue Handler-Tests sichern die Reihenfolge der konfigurierten
  Ed25519-Prüfung über unveränderte Manifestbytes, fehlende oder falsche
  Signaturen vor Staging sowie die Sperre eines lokalen Pakets gegen einen
  offiziellen Namespace.
- Direkte Endpoint-Tests sichern den offiziellen Importauftrag einschließlich
  typisierter Signatur, die Owner-Grenze mit `403` und die deaktivierte
  Kuration mit `404`.
- Direkte RQ-Task-Tests sichern die Übergabe von Trust-Level, Signatur und
  konfiguriertem öffentlichen Schlüssel sowie den Fehler- und Cleanup-Pfad
  für ungültige Shards.
- Keine Produktdatei wurde geändert. Ein erster Testlauf zeigte nur eine zu
  enge Testannahme zur bestehenden Antwortform und wurde im Test korrigiert.

## Verifikation

- Isolierter MariaDB-Harness, nur vier betroffene Testdateien: 15 bestanden,
  0 Fehler, 0 Skips.
- Der Harness entfernte alle temporären Container, Volumes und Netzwerke und
  bestätigte unveränderte Quellbestände.
- `trunk fmt`, `trunk check` und `git diff --check` für die drei geänderten
  Testdateien bestanden.

## Team4S-Bausteine

Nicht anwendbar. Dies ist ein ZockArchive-Testauftrag; keine Grund- oder
zusammengesetzten Team4S-Bausteine wurden gebaut oder umgestellt, daher keine
Storybook-Stories. Sichtbares CSS blieb unverändert.
