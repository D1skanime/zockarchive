---
id: 261211-preserve-refactor-test-ids
type: quick
status: complete
---

# Gespeicherte ROM-Refactor-Testkennungen erhalten

Die EXTRACT-Prüfung behält ihre gespeicherte ID, inspiziert aber weiterhin
`roms/user_mutations.py`, den tatsächlichen Besitzer nach der Aufteilung.
Die gespeicherte DOWNLOAD-ID bleibt ebenfalls erhalten und verifiziert jetzt
die Fassaden-Exporte, die konkreten Content-/Lookup-Preflight-Aufrufe sowie
den gemeinsamen MappingReadContext-/DOWNLOAD-Helfervertrag.

Beide ausdrücklich gespeicherten Knoten liefen gezielt und bestanden. Keine
Produktdatei, kein Checkpoint und keine UAT-Ressource wurde verändert.
