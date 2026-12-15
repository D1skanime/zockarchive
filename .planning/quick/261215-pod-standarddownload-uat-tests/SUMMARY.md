---
quick_id: 261215-pod
job_id: 261214-67de
status: complete
---

# Post-UAT-Tests für Standarddownload und Übersicht

Nach der expliziten Live-UAT-Freigabe sichern direkte Tests die bestätigten
Downloadverträge. Der Endpoint-Test beweist, dass ein aktiver Claim beim
Leeren sichtbar bleibt, ein inaktiver Auftrag nach erneutem Listenabruf nicht
wieder auftaucht und ein neuer Auftrag eine neue ID erhält. Der direkte
Pinia-Test deckt die ROM-spezifische Löschanfrage, das Übernehmen der
anschließend geladenen Serverliste und den unveränderten sichtbaren Zustand
bei einem API-Fehler ab.

Ausgeführt wurden ausschließlich `frontend/src/v2/stores/downloadOrders.test.ts`
(2 bestanden), `backend/tests/endpoints/test_download_transfers.py` (15
bestanden) und `npm run typecheck` (bestanden). Keine Browser-, Klick- oder
Snapshot-Tests und keine vollständige Suite wurden gestartet. Produktcode
blieb unverändert.
