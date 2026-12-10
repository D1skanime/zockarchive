---
quick_id: 261210-vfr
title: Frontend-Regressionsnachweis diagnostiziert
status: complete
---

# Frontend-Regressionsnachweis diagnostiziert

## Befund

Der gespeicherte Vollnachweis ist reines, parsebares Vitest-JSON. Die gleiche
Parserlogik wie im Runner ergibt 1916 bestanden, 0 fehlgeschlagen und 0
übersprungen. Die Suite enthält 521 bestandene Testdateien.

Der betreffende Runnerpfad schreibt nur kombiniertes stdout/stderr in das
Artefakt. Er persistiert `subprocess.returncode` weder im Artefakt noch im
Checkpoint, bevor er bei einem Status außerhalb von 0/1 abbricht. Auch
Service- und Auftragsprotokolle enthalten für diesen Prozess keinen Exitcode
und kein Signal. Deshalb lässt sich rückwirkend nicht belegen, ob der Prozess
nach erfolgreichem JSON-Reporter durch ein Signal, einen Wrapper oder einen
anderen Infrastrukturfehler endete.

Ein gezielter Lauf des gleichen `npm exec vitest run --reporter=json`-Pfads für
die beiden Hero-Testdateien lieferte reines Erfolgs-JSON und Exitcode 0. Damit
ist kein lokaler Reporter- oder npm-Wrapper-Fehler für die direkte Prüfung
reproduzierbar.

## Sichere Folgerung

Der historische 1916er-Nachweis darf nicht als vollständige Regression
wiederverwendet werden: seine Testresultate sind vollständig grün, aber der
fehlende historische Prozessstatus macht seine Ausführungshülle nicht
zuordenbar. Ebenso darf er nicht pauschal als Testfehler gelten.

Die minimale externe Runner-Korrektur ist, in `checked_process` neben dem Log
einen unveränderlichen Prozessbeleg mit exaktem Rückgabecode sowie bei negativem
Rückgabecode dem Signal zu speichern, bevor die Auswertung entscheidet. Erst
mit diesem Beleg kann ein zukünftiger vollständiger JSON-Nachweis kontrolliert
als erfolgreich, fehlgeschlagen oder als Infrastrukturabbruch klassifiziert
werden. Diese Runnerdatei liegt außerhalb des ZA-Checkouts und wurde deshalb
nicht ungefragt geändert.

## Unverändert

Kein Produktcode, keine Tests, keine Migration, Datenbank, Volumes, Medien,
Lernsystemarbeit oder Produktion wurden geändert. Die vollständige Regression
wurde nicht erneut gestartet. Die bestehenden Backend-Nachweise und
historischen Skips bleiben unangetastet.
