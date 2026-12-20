---
quick_id: 261220-phase79-accepted-auth-tests
title: Freigegebene Phase-79-Authentifizierungstests
status: complete
created: 2026-12-20
---

# Direkte Phase-79-Regressionstests

## Plan

1. Nach der menschlichen Live-Freigabe die unabhängigen Redis-Grenzen für
   Konto und Quelle direkt testen, einschließlich des bewussten Erhalts der
   Quellengrenze nach erfolgreicher Konto-Anmeldung.
2. Den fremden administrativen Passwortwechsel mit zwei unabhängigen
   Browser-Sitzungen testen: nur die Ziel-Sitzung wird widerrufen; Admin- und
   Bearer-Kontrolle bleiben gültig.
3. Ausschließlich die neue Limiter-Datei sowie die unmittelbar betroffenen
   Identity- und OAuth-Testdateien in der isolierten Phase-34-Umgebung
   ausführen.

## Verification

- Keine Klick-, Maus- oder Snapshot-Tests.
- Keine Produktänderung und keine Vollsuite.
- Die gezielte Phase-34-Ausführung ist grün und räumt ihre temporären
  Ressourcen selbst auf.
