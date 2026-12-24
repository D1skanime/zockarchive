---
quick_id: 261223-multi-provider-manual-match
status: complete
---

# Mehranbieter-Bestätigung im bestehenden ROM-Matchdialog

## Umsetzung

- Der bestehende zusammengeführte Suchkandidat liefert weiterhin nur
  plattformgefilterte Provider-IDs. Grid und Liste zeigen diese als getrennte
  Bestätigungsauswahl, während die Cover-Auswahl unabhängig bleibt.
- `exact`- und `suggestion`-Kandidaten sind vorausgewählt. `open` bleibt zur
  sichtbaren manuellen Prüfung abgewählt. SteamGridDB bleibt Cover-only.
- Nicht bestätigte Kandidaten erhalten den bestehenden Provider-Link. Nur eine
  aktiv bestätigte Provider-ID ersetzt ihren eigenen Link, ohne andere Links zu
  nullen.
- Jede erfolgreiche bestätigte Provider-ID erzeugt ein eigenes, aus
  Originalname und Plattform abgeleitetes Lernsignal. Der Schlüssel ist bei
  Wiederholung stabil und verhindert doppelte Evidenz.

## Verifikation

- `npm run typecheck` bestanden.
- `python3 -m py_compile backend/endpoints/roms/manual_match.py` bestanden.
- `git diff --check` bestanden.
- Keine Tests, Testsuiten, Browserprüfung, Provider-Anfrage, Datenbank-, NAS-,
  Docker-, Portainer- oder Deployment-Aktion ausgeführt. Browserprüfung ist in
  diesem Projekt dem Root-Live-UAT vorbehalten.

## Offene Root-UAT

Mit den vorhandenen Game-Boy-Daten: mehrere bestätigte Provider-IDs und ein
anderes Cover wählen, dann Links, Metadaten und Medien prüfen. Einen offenen
Kandidaten abgewählt lassen, bestehende Links auf Wiederholung erhalten und
Lernen aus Originalname/Plattform ohne Doppelung kontrollieren. Die offenen
automatischen Medienauswahlfälle bleiben unverändert offen.
