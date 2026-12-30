---
quick: 261229-vof
status: complete
---
# Globale lokale Abhängigkeiten geschützt

Konfliktfakten und Widerrufsvorschau liefern globale lokale Verknüpfungen nur
bei Administratorrolle und `roms.read` im aktuellen Authentifizierungsscope;
andere berechtigte Redaktionsnutzer erhalten für diese Information unbekannt.
Die globale Gruppenanalyse prüft dieselbe Voraussetzung beim Start und Abruf.
Die Bedienung blendet die Analyse ohne diese Berechtigung aus. Katalogeigene
Fakten bleiben unter den vorhandenen Redaktionsrechten verfügbar.

Gezielter Trunk und Frontend-Typecheck bestanden. Es wurden keine Tests oder
Testsuiten gestartet. Ein eigener Commit wurde nicht erstellt, weil die
betroffenen Dateien zugleich noch uncommittete Bestandteile der laufenden
Hauptphase sind; deren Gesamtänderung bleibt für den abschließenden Commit.
