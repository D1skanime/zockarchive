---
quick: 270102-8ii
status: complete
---
# Rollback-UAT Fehlerdiagnose

Ein Lauf auf b71ee3fda beendete nach `before` mit Exit 1. Der Runner bewahrte den pytest-Rohbericht nicht auf; die Ursache ist deshalb nicht bestimmbar und darf weder als Produktfehler noch als Zeitlimit eingeordnet werden. Der einmalige gezielte Nachlauf desselben isolierten Rollbackfalls auf demselben Stand bestand: Scantransaktion 6286 wartete auf Halter 6287 am kanonischen Quell-Lock; nach Rollback endete der Scan mit `completed`. Beide Zeilen, ROM 2, Name und physische Identität blieben erhalten. Kein fremder Dienst oder gemeinsamer Katalog wurde verwendet.

Die Fixture gibt bei künftigen Fehlern zusätzlich ausschließlich Ausnahmeklasse und Position eigener Szenariodateien aus; keine Fehlerwerte oder aufgelösten Konfigurationsdaten. `trunk check backend/tools/za_catalog_source_uat.py` und `git diff --check` bestanden. Der frühere fehlgeschlagene Nachweis bleibt offen, der spätere bestandene Nachweis ist eigenständig dokumentiert.
