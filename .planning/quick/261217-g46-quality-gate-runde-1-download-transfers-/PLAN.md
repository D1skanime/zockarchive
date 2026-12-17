---
quick_id: 261217-g46
status: complete
---

# Quality Gate Runde 1: Download-Transfers-Endpunkt unter das Zeilenlimit zerlegen

## Ziel

`backend/endpoints/download_transfers.py` unter 450 Zeilen bringen, ohne
Routen, Antwortformate oder Authentifizierungsgrenzen zu verändern.

## Umsetzung

1. Die zusammenhängende Download-Order-Serialisierung und sichtbare
   Order-Auflösung in ein fachlich benanntes Endpoint-Hilfsmodul extrahieren.
2. Den Router auf Routenkoordination reduzieren und die bestehenden Aufrufe
   über die neue Schnittstelle weiterführen.
3. Gezielten Lint und Python-Kompilierung ausführen. Keine Tests vor UAT.
