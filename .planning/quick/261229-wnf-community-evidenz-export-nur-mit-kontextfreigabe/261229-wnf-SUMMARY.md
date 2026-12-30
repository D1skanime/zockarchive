---
status: complete
---
# Community-Evidenz und öffentliche Quellkontexte

Lernbelege aus privaten Entwürfen werden nur exportiert, wenn Nutzungsrechte,
eine ausdrückliche separate Bestätigung zur öffentlichen Weitergabe aller
ursprünglichen Kontextangaben und die redaktionelle Freigabe dieser Revision
vorliegen. Vorhandene Felder erhalten die Kontextbestätigung nicht automatisch.
Änderungen erzeugen neue Revisionen und erfordern erneute Prüfung. Die
Vorschlagsoberfläche erklärt die getrennte Bestätigung; ausgeschlossene Felder
werden bei der Exportzählung nicht als freigegeben gemeldet. Die Einzelprüfung
zeigt die aktuelle Bestätigung und bekannte frühere Bestätigungen im Verlauf.

Migration 0192 wurde in isolierten MariaDB- und PostgreSQL-Datenbanken hoch- und
zurückmigriert. Eine kleine synthetische Beobachtung bestätigte den Ausschluss
bei bloßem Nutzungsrecht und bei fehlender Redaktion sowie den Einschluss erst
nach beiden Freigaben. Scoped Trunk war grün. Frontend-Typecheck war ebenfalls grün. Keine Tests, Browser, externe Dienste oder dauerhafte Stacks.
Die betroffenen Dateien überlappen die laufende Phase und sind noch nicht
separat committet. Diese Korrektur ersetzt nicht die offene revisionsgebundene
Herausgeberfreigabe in Plan 08.
