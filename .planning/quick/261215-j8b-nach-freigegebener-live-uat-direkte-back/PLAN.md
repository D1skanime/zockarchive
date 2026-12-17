---
quick_id: 261215-j8b
job_id: 261214-67de
status: complete
---

# Direkte Tests nach freigegebener Standarddownload-UAT

1. Den abgenommenen Backend-Vertrag für neue und wiederverwendete Download-
   Orders direkt prüfen: öffentliche Planeintrags-UUIDs, Claim, Beobachtung,
   Abschluss und ein ungültiger Entry-Fehlerpfad.
2. Die reine Frontend-Zuordnung einer Manifest-Planeintrags-UUID zu ihrem
   Order-Eintrag für Einzel- und Mehrfachauswahl testen; interne numerische
   IDs dürfen nicht als Ersatz akzeptiert werden.
3. Nur diese neuen bzw. direkt betroffenen Tests ausführen und die Ergebnisse
   dokumentieren. Produktcode, UAT-Daten und Browserautomation bleiben
   unverändert.
