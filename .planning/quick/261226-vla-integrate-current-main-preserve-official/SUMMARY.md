---
id: 261226-vla
status: complete
---

# Schnellaufgabe: Main integrieren und Freigabehinweis korrigieren

## Umsetzung

- Den aktuellen `main`-Stand mit dem Schnellscan als Phase 86 integriert.
- Die unabhängige Signaturphase konfliktfrei als Phase 87 fortgeführt und die
  Auftragsbindung aktualisiert.
- Den Hinweis für nicht berechtigte Herausgeberkonten korrigiert: aktivierte,
  aber eigentümerbeschränkte Kuration erscheint nicht mehr als deaktiviert.
- Eine temporäre, private MariaDB/Redis/Medien/Cache-Instanz mit ephemerem
  Ed25519-Schlüssel für den Import- und Aktivierungsablauf genutzt und danach
  bereinigt.

## Nachweis

- Gültiges offizielles Paket: gestaged und aktiviert.
- Manipuliertes Manifest, manipulierte Shard-Datei, fremder Schlüssel und
  lokales Paket im offiziellen Namespace: jeweils abgelehnt; aktive offizielle
  Generation blieb unverändert.
- Herausgeber-Owner und zweites Administratorkonto an echten Endpunkten
  geprüft: nur der konfigurierte Owner erhält Kurationszugriff.
- `npm run typecheck` und `npm run build` erfolgreich; keine neue Testsuite
  gestartet.

## Einschränkungen

Die isolierte Instanz enthielt absichtlich keine Bibliothekszuordnung. Der
Browser-Login und die responsive Kontogrenze wurden geprüft; die paketbezogenen
End-to-End-Schritte liefen über die normalen authentifizierten API- und
Workerpfade der selben Instanz.
