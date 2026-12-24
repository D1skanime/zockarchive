---
quick_id: 261223-multi-provider-native-id-persistence
status: complete
---

# Persistierbare native Anbieter-ID bei manueller Mehranbieter-Zuordnung

## Ursache

Die Mehranbieter-Checkbox übergab die vorhandene `ss_id` korrekt. Der
existierende ScreenScraper-Setter lud diese native ID erneut und verwarf sie
anschließend bei bytegenauer Titelprüfung: Anbieter-Schreibweisen wie
`Asterix` und `Astérix` waren dadurch trotz derselben bestätigten
plattformgefilterten Spielidentität nicht persistierbar.

## Umsetzung

- Der bestehende Setter vergleicht Titel nun nach Unicode-Transliteration und
  Entfernung reiner Trennzeichen.
- Andere Wörter bleiben Teil des Vergleichs. Abweichende Fortsetzungen,
  Ausgaben oder Editionen werden weiter nicht als ScreenScraper-Link
  übernommen.
- Die Backend-Architekturdokumentation beschreibt die Persistenzgrenze.

## Verifikation

- `PYTHONPYCACHEPREFIX=/tmp/za-261223-pycache uv run python -m py_compile backend/handler/metadata/ss_provider_selection.py` bestanden.
- `trunk check backend/handler/metadata/ss_provider_selection.py docs/BACKEND_ARCHITECTURE.md` bestanden.
- `git diff --check` bestanden.
- Keine Tests oder Testsuiten, Browserprüfung, Provider-Abfrage, Datenbank-,
  NAS-, Docker-, Portainer- oder Deployment-Aktion ausgeführt.

## Offene Root-UAT

Mit ROM7079 die schon sichtbare IGDB- und ScreenScraper-Auswahl bestätigen und
prüfen, dass `ss_id` als verknüpfter Metadatenanbieter bleibt, ohne IGDB oder
den Originalnamen zu verändern. Anschließend Lernen und den begrenzten
Medienabruf nur für die tatsächlich bestätigten Provider prüfen. Die offenen
automatischen Medienauswahlfälle bleiben unverändert offen.
