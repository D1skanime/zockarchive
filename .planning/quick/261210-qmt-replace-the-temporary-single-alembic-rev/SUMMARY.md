---
quick_id: 261210-qmt
title: Temporäre Alembic-UAT-Bindung checkoutsauber gemacht
status: complete
---

# Temporäre Alembic-UAT-Bindung checkoutsauber gemacht

## Ergebnis

Die einzelne Datei-Bindung wurde durch eine vollständige, externe Kopie des
Alembic-Versionsordners ersetzt. Diese Kopie enthält alle auf dem Hero-Branch
vorhandenen Versionsdefinitionen sowie die zuvor gegen den geparkten
Lernsystembranch geprüfte 0161-Definition. Ausschließlich der externe Ordner
wird jetzt schreibgeschützt nach `/app/backend/alembic/versions` eingebunden.

Damit liegt kein verschachteltes Dateiziel mehr in dem gleichzeitig als
`/app/backend` eingebundenen Checkout. Der leere, unversionierte
`0161_metadata_learning.py`-Rest wurde entfernt und kann durch diese
Mount-Topologie nicht erneut erzeugt werden.

## Nachweise

- Die externe 0161-Datei stimmt mit der Definition des geparkten
  Lernsystembranches überein; sie wurde nicht in den Hero-Checkout übernommen.
- Der UAT-Cleanup mit den gemeldeten Aufbewahrungen lief durch, anschließend
  lief der projektseitige UAT-Prepare (`docker restart pgdp-dev`). Der Dienst
  antwortete danach wieder lokal, die Verzeichnis-Bindung war schreibgeschützt,
  und der Checkout blieb sauber ohne vorhandene oder getrackte 0161-Datei.
- Nach Cleanup und Neustart wurde die authentifizierte Hero-Medienroute eines
  vorhandenen Spiels erneut auf 3440x1308 und 390x844 aufgerufen. Desktop zeigt
  Bühne und Medienauswahl, Mobil die responsive Spielansicht.

## Unverändert

Die Root-Live-Freigabe des Hero-Fixes und Beta 28 bleibt gültig. Es gab keine
Produktcode-, Migrations-, Datenbank-, Volume-, Medien- oder
Lernsystemänderung. Keine Tests oder vollständige Testsuite wurden gestartet.
