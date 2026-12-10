---
quick_id: 261210-vog
title: Isolierte Frontend-Vitest-Gruppen mit Prozessbeleg gemessen
status: complete
---

# Isolierte Frontend-Vitest-Gruppen mit Prozessbeleg gemessen

## Messung

Der zweite historische Vollversuch endete um 22:45 UTC. Die externe
Runner-Ergänzung zum Schreiben von `*.process.json` wurde erst um 22:47 UTC
installiert. Deshalb besitzt keiner der beiden historischen Vollversuche einen
Rückgabecode- oder Signalbeleg; die konkrete historische Exitursache lässt sich
nicht nachträglich messen.

Mit dem aktualisierten Runnerpfad liefen drei isolierte, über die Suite
verteilte Dateigruppen. Alle Sidecars melden `returncode: 0`, `signal: null`
und einen SHA-256-Hash des jeweiligen JSON-Logs:

- frühe Gruppe: 399 Tests bestanden,
- mittlere Game-Details-Gruppe: 18 Tests bestanden,
- späte Komponenten-/Store-Gruppe: 18 Tests bestanden.

Damit bestanden 435 gezielt gemessene Frontend-Tests ohne Reporter-, npm- oder
Prozessabschlussfehler.

## Folgerung

Die Messung belegt keinen reproduzierbaren Frontend-Exitfehler. Die vollständigen
historischen JSON-Berichte bleiben erhalten, aber ohne damals erzeugten
Prozess-Sidecar nicht kontrolliert als Vollregression wiederverwendbar. Eine
weitere Vollfrontend-Ausführung wäre ohne neue, nachgewiesene Ursache eine
verbotene blinde Wiederholung und wurde nicht gestartet.

Keine Produktdatei, Testanforderung, Ressourcenbegrenzung, Migration,
Datenbank, Volume, Medienauswahl, Lernsystemarbeit oder Produktion wurde
geändert. Die Backend- und historischen Skip-Nachweise bleiben unverändert.
