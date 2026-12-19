---
quick_id: 261218-gls
job_id: 261218-2915
phase: 77
scope: repair
---

# Quick-Plan: Reviewbefunde zu Downloadvorbereitung und Warteschlange

1. Den Manifestpfad einer Datei relativ zu `Rom.full_path` bilden, damit die
   persistierte manuelle Kategorie das passende Manifestmitglied findet.
2. Die bestehende, abgesicherte bedarfsweise Inventarvorbereitung vor der
   Ordner-Eignlichkeitsprüfung wiederherstellen.
3. Warteschlangenstatus vollständig und übersetzt darstellen; Lade- und
   Leerhistorie in allen vorhandenen ROM-Lokalen ergänzen.

## Nachweis

Kein Testlauf und keine neuen Tests vor Live-UAT. Nach der Umsetzung werden
Diff, JSON-Syntax und die zulässigen Frontend-Checks geprüft. Die vom Auftrag
gewünschte Browserprüfung erfolgt nur über die freigegebene Dev-Laufzeit.
