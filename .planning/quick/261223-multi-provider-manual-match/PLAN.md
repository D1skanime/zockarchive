---
quick_id: 261223-multi-provider-manual-match
job_id: 261223-d4e0
status: complete
---

# Mehranbieter-Bestätigung im bestehenden ROM-Matchdialog

## Ziel

Den vorhandenen Such- und Zuordnungsablauf so erweitern, dass eine bestätigte
Spielidentität mehrere ausdrücklich gewählte, bereits plattformgefilterte
Provider-IDs speichern kann. Die Coverwahl bleibt davon unabhängig. Nicht
gewählte Kandidaten dürfen bestehende Provider-Verknüpfungen nicht löschen.

## Schritte

1. Bestehende zusammengeführte Suchkandidaten, Match-Payload und manuelle
   Lernmutation prüfen. Keine weitere Suche oder Providerauflösung hinzufügen.
2. In beiden vorhandenen Detailansichten bestätigbare Anbieter anzeigen,
   sichere Lernstufen vorauswählen und offene Kandidaten zur bewussten Auswahl
   lassen. Cover-Auswahl separat halten.
3. Den Payload additiv machen, alle bestätigten Anbieter aus dem ursprünglichen
   Dateinamen und der Plattform lernen lassen und Wiederholungen deduplizieren.
4. Architekturhinweise aktualisieren und nur Frontend-Typecheck, Python-Compile
   und Diff-Whitespace prüfen. Keine Tests, Browser-, Provider-, Datenbank- oder
   Laufzeitaktionen starten.
