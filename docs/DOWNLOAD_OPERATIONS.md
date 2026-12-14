# Standarddownload und Wiederaufnahme

Der Standarddownload von ZockArchive übergibt jede ausgewählte Originaldatei
einzeln an den Downloadmanager des Browsers. Eine ISO bleibt eine ISO mit ihrem
Originaldateinamen. Bereits vorhandene RAR-, ZIP- oder 7z-Teile bleiben eigene
unveränderte Dateien. ZockArchive erstellt für diesen Modus keine Rohteile,
keine zusammengesetzte Datei und kein zusätzliches ZIP.

## Vorbereitung und Übertragung

Bevor ein Download bereitsteht, prüft ZockArchive die berechtigte Quelle einmal
und speichert Dateiversion, Gesamtprüfsumme und Blocknachweise. Während einer
Übertragung liest der Server nur die angeforderten Blöcke, prüft sie gegen diese
Nachweise und sendet sie anschließend. Eine vollständige erneute Prüfung der
unveränderten Quelldatei findet nicht vor jedem Start oder Fortsetzen statt.
Eine gesonderte Abschlussprüfung kann später angeboten werden; der
Standarddownload behauptet nicht, dass der Browser die Datei lokal gespeichert
oder geprüft hat.

## Fortsetzen und Berechtigung

Die Downloadadresse enthält weder Zugangsdaten noch einen Bearer-Token. Sie
bleibt für die gespeicherte Dateiversion verwendbar, solange die Sitzung,
Berechtigung, Sichtbarkeit und Quelle noch gültig sind. Der Browser-Downloadmanager
entscheidet, ob und wann er eine Range-Anfrage zum Fortsetzen stellt. Bei
abgelaufener Sitzung ist eine erneute Anmeldung nötig. Haben sich Rechte oder
Quelle geändert, wird die Anfrage sicher abgewiesen oder als vollständige
aktuelle Datei neu begonnen. ZockArchive mischt niemals Abschnitte zweier
Dateiversionen.

## Ordner und Browsergrenzen

Bei mehreren Dateien startet der Browser für jede Datei einen eigenen Download.
Browser können weitere automatische Downloads blockieren; dann kann jede
angezeigte Originaldatei über ihre eigene Startaktion erneut übergeben werden.
Browser verwalten Pause, Abbruch, Fortsetzen und den lokalen Speicherort.
ZockArchive zeigt nach der Übergabe nur die serverseitige Übergabe oder
beobachtete Auslieferung und kennzeichnet das lokale Ergebnis als unbekannt.
Insbesondere garantiert ein Browserdownload nicht, dass die Unterordnerstruktur
der Quelle auf dem Zielrechner erhalten bleibt.
