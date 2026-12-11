---
id: 261211-full-regression-rom-refactor
type: quick
status: complete
---

# Vollregression nach ROM-Aufteilung reparieren

Die Runtime-NameErrors waren bereits durch die vorhandenen Refactor-Commits
behoben: 22 exakt betroffene Laufzeitfälle bestanden ohne neue Änderung.
Verbleibende Fehler waren Quellvertrags-Tests, die noch die entfernte ROM-
Fassade patchten oder untersuchten. Sie prüfen jetzt die fachlich zuständigen
Module: Mutation, User-Mutation, Query-Search, Content und Lookup. Die
Berechtigungs- und Capability-Verträge bleiben dabei ausdrücklich erhalten.

Die gezielte Nachprüfung umfasste 27 offene Fälle und 1 anschließenden
Migrationsvertragsfall, alle grün. Die zwei nach dem Startmanifest hinzugefügten
Lern-Testknoten liefen ebenfalls in der 27er-Gruppe. Die drei Befunde mit
`inventory did not reach output 129` waren reine 20-Sekunden-Fristausreißer;
gemäß Auftrag erfolgte dafür keine Produkt- oder Teständerung und kein
Wiederholungslauf. Keine vollständige Suite lief lokal.
