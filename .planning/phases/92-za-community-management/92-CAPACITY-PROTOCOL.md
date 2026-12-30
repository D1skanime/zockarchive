# Reproduzierbare Messpunkte für Community Management

Große 100.000-/500.000-Datensätze, neun Millionen Sprachtexte und
Gleichzeitigkeitslast dürfen erst nach separater Freigabe ausgeführt werden.
Dieser Ablauf ist eine Messvorlage und behauptet keine erreichte Kapazität.
Nur eine isolierte temporäre Datenbank und synthetische, nicht private Daten
verwenden; weder Provider, NAS noch bestehende Stacks und Daten berühren.

1. Für MariaDB und PostgreSQL separat eine leere temporäre Instanz mit den
   aktuellen Migrationen anlegen. Datensatzgröße, Sprachverteilung, Anteil
   fehlender Texte, Konflikte, Duplikate und Widerrufe vorab festlegen. Reihenfolge
   und Zufallssamen dokumentieren; keine Zugangsdaten protokollieren.
2. Indizes und Coverage in begrenzten Batches aufbauen. Vor und nach einem
   kontrollierten Abbruch Cursor, Zustand, Zeilenzahl und Wiederanlauf ohne
   Duplikate erfassen. Einen Generationswechsel während des Aufbaus prüfen.
3. Jeweils erste und späte Seiten mit 50 und 100 Zeilen für Titel, Anbieter-ID,
   Plattform, Sprache, Beitragsstatus, Konflikt und Evidenz messen. SQL-Zahl,
   tatsächlichen EXPLAIN-Plan, p50/p95-Latenz und Ergebniszahl erfassen; eine
   nicht unterstützte oder nicht indexgestützte Kombination ausdrücklich nennen.
4. Filterauswahl, Vorschau, Ausführung, Abbruch und Wiederaufnahme mit definierten
   Ausnahme- und Ausschlussanteilen messen. Pro Batch SQL-Zahl, Dauer, CPU-Zeit,
   Spitzen-RSS und Datenbankwachstum erfassen. Prüfen, dass keine ID-Gesamtliste
   an den Client geht und die Arbeit nach einem Generationswechsel stoppt.
5. Paketvorschau, Shard-Erstellung, Widerruf und getrennten Empfänger mit
   unveränderten und fehlerhaften Basen messen. Unabhängige Evidenz und lokale
   Korrekturen vor und nach Rollback vergleichen; Empfängerreichweite unbekannt
   lassen, wenn sie nicht lokal belegt ist.
6. Ergebnisse mit Maschinenklasse, Datenbankversion, Batch-/Seitengröße,
   Workerzahl, Warteschlangenzeiten, CPU, RSS, Datengröße und Queryplänen
   dokumentieren. Zielwerte und tatsächlich gemessene Werte getrennt ausweisen;
   eine kleine Fixture ist kein Nachweis für große Bestände. Temporäre Ressourcen
   nach dem Lauf kontrolliert entfernen.
