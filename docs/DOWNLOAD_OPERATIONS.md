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

## Downloadübersicht leeren

Die Aktion „Downloadliste leeren“ blendet nur Aufträge aus, für die kein
aktiver serverseitiger Claim mehr besteht. Sie löscht weder Originaldateien auf
dem Server noch Dateien im Browser und beendet keinen laufenden Download. Die
ausgeblendeten Aufträge bleiben auditierbar gespeichert, erscheinen aber auch
nach einem Neuladen nicht erneut in der Übersicht. Ein später neu gestarteter
Download erhält einen neuen regulären Auftrag.

Ein einzelner abgeschlossener oder anderweitig inaktiver Dateieintrag kann
ebenso aus der Historie ausgeblendet werden. Auch dies löscht keine
Originaldatei, keine Browserdatei und keinen Auditdatensatz. Solange für einen
Eintrag ein aktiver serverseitiger Claim besteht, bleibt die Aktion gesperrt:
ZockArchive bricht dadurch keinen nativen Browserdownload ab.

## Isolierte Standarddownload-UAT

Die Root-UAT verwendet ausschließlich eine getrennte, synthetische Quelle mit
eigenem Datenbank- und Queue-Container. Ihre Quelldateien sind im UAT-Stack
schreibgeschützt eingehängt. Die Einrichtung und der Scan erfolgen über den
normalen ZA-Ablauf, nicht durch Datenbankimporte. Synthetisch benannte
Archivteile sind keine echten Archive und beweisen keine Entpackbarkeit.

Die UAT kann eine kleine einzelne ISO auf Originalname, Größe und SHA-256
vergleichen. Eine zusätzliche Sparse-Datei oberhalb von 4 GiB prüft nur die
numerische Range-Adressierung und ist kein 120-GB-Durchsatznachweis. Firefox
und ein unterstützter Chromium-Browser müssen den nativen Browserpfad,
Anmeldung, Wiederaufnahme und Mehrfachdownload separat bestätigen. Ein
kontrollierter Browserabsturz oder Rechnerneustart bleibt offen, bis Root ihn
tatsächlich ausführt.

Vor der angenommenen Root-UAT werden keine Verhaltenstests oder Storybook-
Stories ergänzt. Nach ausdrücklicher Annahme können gezielte Downloadverträge,
Browser-/Komponentenabdeckung und anschließend die ki-run-Regression folgen.
