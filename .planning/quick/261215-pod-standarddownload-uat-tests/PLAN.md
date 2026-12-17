---
quick_id: 261215-pod
job_id: 261214-67de
status: complete
---

# Post-UAT-Tests für Standarddownload und Übersicht

1. Den bestätigten Standarddownload-Vertrag ausschließlich direkt über den
   bestehenden API-Test absichern: aktiver Claim bleibt bei der
   Historienbereinigung sichtbar; inaktive Aufträge verschwinden dauerhaft und
   ein neuer Auftrag wird sauber angelegt.
2. Den Pinia-Store direkt testen: `clearHistory` ruft die persistente API mit
   der ROM-ID auf, übernimmt die erneut geladene Serverliste und behält bei
   einem Fehler den sichtbaren Zustand.
3. Nur diese neuen bzw. direkt betroffenen Testdateien und den Typecheck
   ausführen; keine Browser-, Klick-, Snapshot- oder Gesamtsuite starten.
