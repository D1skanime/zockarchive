---
quick_id: 261205-xax
title: ZA-Dev-UAT-Bereitschaft nach widerrufener isolierter Testanforderung
status: planned
created: 2026-12-06
---

# Bestehendes ZA-Dev sicher für die Provider-Medien-UAT vorbereiten

## Ursache und verbindliche Grenze

Die frühere Anforderung an eine tokenisierte, isolierte Pytest-Umgebung ist
durch den Menschen widerrufen. Der direkte Pytest-Lauf aus Phase 60 war daher
kein bestandener Nachweis, darf aber auch nicht durch eine auf Löschung oder
Reset ausgelegte Suite gegen die reale Dev-Bibliothek ersetzt werden. Dieser
Quick-Task prüft ausschließlich den bereits laufenden ZA-Dev-Stack und dessen
normale App- und API-Wege. Er erzeugt, startet oder konfiguriert keine Stacks,
Container, Datenbanken, Volumes oder Testumgebungen und ändert weder Secrets
noch Provider-Konfiguration noch bestehende Nutzerdaten.

Automatisierte Backend-Tests bleiben offen, solange sie nur über eine
destruktive beziehungsweise isolierte Datenbankstrecke möglich sind. Fixture-
oder Cache-Beobachtungen sind ausdrücklich kein Live-Provider-Nachweis. Es
gibt keine Browser-Automation, keine externe Provider-Abfrage und keine
Behauptung einer erfolgreichen Authentifizierung, wenn die bestehende Dev-
Konfiguration einen Provider deaktiviert oder der Zugriff fehlschlägt.

## Umsetzung

1. **Bestehendes ZA-Dev und den sicheren Prüfraum feststellen.** Erfasse mit
   rein lesenden Status- und Health-Abfragen den tatsächlich bereits laufenden
   ZA-Dev-Stack, die Branch-HEAD-SHA, den lokalen Dienstendpunkt sowie den
   Migrationsstand, ohne `docker compose up`, `down`, `run`, Testcontainer,
   Datenbank-Reset oder Konfigurationsausgabe zu verwenden. Stelle fest, ob
   eine vorhandene Dev-Bibliothek und ein bereits vorhandener, sicher
   identifizierbarer Medienkandidat für nicht-destruktive Prüfungen verfügbar
   sind. Verwende nur einen eindeutig agent-eigenen, zulässigen Testdatensatz,
   falls dieser ohne Löschen, Überschreiben oder Provider-Live-Abruf angelegt
   werden kann. Fehlt ein solcher Datensatz oder eine erforderliche
   Berechtigung, führe nur lesende Checks durch und dokumentiere die konkrete
   offene Funktion ehrlich statt Ersatzdaten oder eine neue Umgebung zu
   erzeugen.

2. **Normale Dev-Abläufe ohne Datenverlust nachvollziehen.** Prüfe über die
   vorhandenen lokalen App-/API-Wege nur sichere, nicht-destruktive Aktionen:
   gespeichertes Providerinventar bei explizitem Refresh, die getrennten
   Rollen Artwork, Screenshot, Logo und Libretro Title Screen, Persistenz und
   Reload sowie die Unverändertheit von Uploads, aktiven Auswahlen und
   unterdrückten Providerbildern. Behandle deaktivierte Quellen,
   Authentifizierungsfehler und nicht vorhandene sichere Beispieldaten als
   getrennte, nicht wiederholte Befundklassen. Keine reale Provider-Suche,
   keine Änderung an Credentials, keine Löschung und keine pytest- oder
   migrationsschreibende Testausführung gegen Dev. Halte ausschließlich
   redigierte Ergebnisarten, Ressourcennamen und Verhaltensresultate fest,
   niemals Umgebungswerte, Zugangsdaten oder Compose-Konfiguration.

3. **Phase-60-Nachweise, unabhängige Prüfung und Root-Handoff aktualisieren.**
   Passe `60-CONTEXT.md`, den betroffenen Plan 60-04, `60-VALIDATION.md`,
   `60-UAT.md`, `60-REVIEW.md` und `60-VERIFICATION.md` an den widerrufenen
   Testumgebungsvertrag an. Ersetze weder offene automatisierte Tests durch
   Erfolgsaussagen noch historische Testblockade durch einen pauschalen
   Abschluss. Dokumentiere stattdessen ausgeführte Dev-Checks, nicht geprüfte
   Fälle, Daten- und Sicherheitsgrenzen, getesteten SHA und die konkrete
   lokale Adresse für Root. Hole einen frischen unabhängigen Review der
   Änderungen und der behaupteten Testabdeckung ein, korrigiere dessen echte
   Befunde und ergänze dessen Resultat in `60-REVIEW.md`. Erstelle den
   Quick-`SUMMARY.md` und aktualisiere `.planning/STATE.md`; der UAT-Handoff
   muss kurze Root-Schritte für Erreichbarkeit, Bibliothek, Refresh,
   Rollenprüfung, Reload und Schutz vorhandener Medien enthalten und explizit
   festhalten, dass Root die Browserprüfung auf Desktop und Mobil selbst
   durchführt.

## Direkt betroffene Dateien

- `.planning/phases/60-za-provider-medien-vollst-ndig-und-einzeln-verifizieren/60-CONTEXT.md`
- `.planning/phases/60-za-provider-medien-vollst-ndig-und-einzeln-verifizieren/60-04-PLAN.md`
- `.planning/phases/60-za-provider-medien-vollst-ndig-und-einzeln-verifizieren/60-VALIDATION.md`
- `.planning/phases/60-za-provider-medien-vollst-ndig-und-einzeln-verifizieren/60-UAT.md`
- `.planning/phases/60-za-provider-medien-vollst-ndig-und-einzeln-verifizieren/60-REVIEW.md`
- `.planning/phases/60-za-provider-medien-vollst-ndig-und-einzeln-verifizieren/60-VERIFICATION.md`
- `.planning/quick/261205-xax-za-dev-uat-bereitschaft-nach-widerrufene/261205-xax-PLAN.md`
- `.planning/quick/261205-xax-za-dev-uat-bereitschaft-nach-widerrufene/SUMMARY.md`
- `.planning/STATE.md`

## Abnahmekriterien

- Der Nachweis nennt ausschließlich bereits vorhandene ZA-Dev-Ressourcen und
  enthält keine neue Stack-, Container-, Datenbank-, Volume- oder
  Testumgebungsaktion.
- Kein Pytest, keine DB-Reset-Suite und keine migrationsschreibende
  Testausführung richtet sich gegen die reale Dev-Bibliothek. Nicht sicher
  ausführbare automatisierte Testfälle stehen als offen in der Validation.
- Phase 60 trennt beobachtete Dev-Ergebnisse, blockierte Provider- oder
  Berechtigungszustände und weiterhin offene Nachweise nachvollziehbar.
- Root erhält Adresse, Branch-SHA, Gesundheits- und Bibliotheksstatus sowie
  konkrete Browser-UAT-Schritte, ohne dass der Agent Browser-Automation oder
  Desktop-/Mobil-Sichtprüfung behauptet.
- Ein unabhängiger Review ist mit Ergebnis und behobenen Befunden dokumentiert;
  `SUMMARY.md` und `STATE.md` protokollieren nur tatsächlich ausgeführte
  Arbeiten.
