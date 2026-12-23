---
quick_id: 261223-multi-provider-native-id-persistence
job_id: 261223-d4e0
status: in_progress
---

# Persistierbare native Anbieter-ID bei manueller Mehranbieter-Zuordnung

## Ziel

Eine im bestehenden, plattformgefilterten Suchergebnis vorhandene und bewusst
bestätigte ScreenScraper-ID darf nicht wegen äquivalenter Unicode- oder
Interpunktions-Schreibweisen des Anbietertitels verworfen werden. Die vorhandene
Schutzgrenze gegen abweichende Titel, Fortsetzungen und Editionen bleibt bestehen.

## Schritte

1. Datenfluss der bestehenden ID vom zusammengeführten Treffer über den
   Formular-Payload bis zum ScreenScraper-Setter nachvollziehen.
2. Ausschließlich den vergleichenden Schutz im vorhandenen Setter so
   normalisieren, dass Akzente und bedeutungslose Trennzeichen keine korrekt
   gewählte native ID entfernen.
3. Architekturhinweis und Quick-Zusammenfassung ergänzen; nur gezielte
   statische Prüfungen ausführen. Keine Tests, Provider-Abfragen, Datenbank-
   oder Browseraktionen.
