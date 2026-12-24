---
quick_id: 261224-rom-media-refresh-source-scope
status: complete
---

# ROM-spezifische Medienaktualisierung an Herkunft und Ergebnis koppeln

## Ursache

Der nachgewiesene `lookup`-Fehler entstand vor dem Providerabruf: Eine ältere
Cover-URL ohne gespeichertes Inventar akzeptierte nur IGDB oder Steam als
Herkunft, obwohl ROM7110 ausdrücklich mit ScreenScraper und SteamGridDB
verknüpft ist. Unabhängig davon erzeugte eine ROM-Operation für alle
Game-Boy-Mappings einen Befehl. Der lokale Befehl versuchte anschließend, die
NAS-ROM zu checkpointen, und wurde korrekt mit `source_outside_mapping`
abgewiesen.

## Umsetzung

- ROM-spezifische Scanbefehle werden anhand des bestehenden `path_mapping`
  auf die tatsächliche Quellzuordnung jeder ROM reduziert.
- ScreenScraper-, SteamGridDB- und LaunchBox-IDs erlauben den vorhandenen
  regulären Katalogabruf, wenn nur eine alte URL und noch kein Inventar
  vorliegt. Sie schreiben keine herkunftslose URL als Provider-Zuordnung.
- Abruf-, Transport- und Verarbeitungsfehler werden als Provider-Medienwarnung
  gezählt und als Ergebniseintrag festgehalten. Der Dialog behält Warn- und
  terminale Fehlermeldungen sichtbar, nachdem der Button wieder verfügbar ist.
- Die unveränderte Checkpoint-Prüfung bleibt für echte Quellen außerhalb des
  zugeordneten Mappings wirksam.

## Verifikation

- `PYTHONPYCACHEPREFIX=/tmp/za-261223-pycache uv run python -m py_compile backend/handler/scan_operation_commands.py backend/endpoints/sockets/scan_media.py backend/endpoints/sockets/scan_platform_execution.py` bestanden.
- `npm run typecheck` bestanden.
- Gezielter `trunk check` für die geänderten Backend-, Frontend- und
  Dokumentationsdateien bestanden.
- `git diff --check` bestanden.
- Keine Tests oder Testsuiten, Browserprüfung, Provider-Abfrage, Datenbank-,
  NAS-, Docker-, Portainer- oder Deployment-Aktion ausgeführt.

## Offene Root-UAT

ROM7110 mit SS69990 und SGDB33831 erneut über **Medien aktualisieren** starten.
Prüfen: nur das NAS-Mapping wird verwendet, Katalogmedien können eintreffen,
und ein realer Abruffehler bleibt als Warnung im Dialog sichtbar. Danach die
offenen Fälle automatische Hero-/Logo-Aktivierung, animierter Hero sowie
stabile Auffüllung bis maximal fünf mit den vorhandenen echten Medien prüfen.
