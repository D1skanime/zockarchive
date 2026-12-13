---
quick_id: 261213-uvr
job_id: 261213-26a4
title: Direkte Regression für getrennte Übersichtssammlungen
status: in_progress
---

# Plan

Die Live-UAT ist freigegeben. Dieser Quick-Schritt ergänzt ausschließlich einen
direkten Composable-Vertrag und die Planungsdokumentation.

1. `useGameDetailsOverviewData.test.ts` erweitert den direkten Datenpfad-Test:
   Provider-Sammlungen bleiben als Übersichtschips in Spielinformationen;
   persönliche ZA-Sammlungen bleiben als eigenständige Collection-Tiles. Keine
   Interaktions-, Render- oder Snapshot-Prüfung.
2. Nur diese betroffene Vitest-Datei ausführen, Ergebnis dokumentieren und die
   Änderungen getrennt committen. Für die jüngste Label-/Trennungsänderung
   entstand kein neuer oder umgestellter Baustein; deshalb ist keine zusätzliche
   Story erforderlich.
