---
quick_id: 261223-owned-media-selection-refill
job_id: 261223-d4e0
status: planned
phase: 84-za-automatische-erst-auswahl-vorhandener-spielmedien
---

# Nachbesserung der automatischen Medienauswahl

## Ziel

Rollen ohne Kandidaten bleiben nach einer gueltigen Erstidentifikation als
automatisch ausstehend markiert. Die bestehende Medienpublikation fuellt nur
diese Rollen nach und ergaenzt automatische Galerien stabil bis zu fuenf
geeigneten Bildern. Manuelle und bewusst geleerte Rollen bleiben unveraendert.

## Schritte

1. Den persistenten Auswahlursprung um einen automatischen Pending-Zustand
   erweitern und die rollenbezogene Auswahlpolitik aus dem Placement-Mixin
   herausloesen, damit die Laufzeitdatei unter ihrem Limit bleibt.
2. Die gesperrten Provider-, Upload- und Steam-Publikationsgrenzen an die
   automatische Nachfuellung anbinden. Steam kennzeichnet nur seine eigene
   bekannte automatische Galerieinitialisierung, ohne historische unbekannte
   Platzierungen umzudeuten.
3. Backend-Architekturdokumentation sowie Quick-Summary und STATE aktualisieren.
   Nur statische, neue Nachweise ausfuehren, keine Tests, Browserautomation,
   Provider-, NAS-, Datenbank-, Docker- oder Deployment-Aktionen.

## Akzeptanzkriterien

- Fehlende Hero-/Logo-Kandidaten erhalten einen dauerhaften Pending-Status und
  werden nach einer spaeteren regulären Publikation einmalig aktiviert.
- Automatische Overview-/Background-Platzierungen werden ohne Rotation bis
  maximal fuenf ergänzt. Overview akzeptiert nur Screenshots; Backgrounds
  verwenden Artwork und Screenshots, soweit beim stabilen Auffuellen Platz ist.
- Manuelle und bewusst geleerte Rollen bleiben rollenunabhaengig gesperrt.
- Historische Platzierungen ohne bekannte automatische Quelle werden nicht
  nachtraeglich klassifiziert oder massenhaft befuellt.
- Root prueft die benoetigten Desktop-/Mobil-Browserablaeufe live. Diese
  Agentenaufgabe startet keine Browserpruefung, weil die Projektregel sie
  untersagt.

## Verifikation

Nur `python -m compileall` fuer die veraenderten Backend-Module, die gezielte
Zeilenlimitpruefung und `git diff --check`. Keine Testsuite.
