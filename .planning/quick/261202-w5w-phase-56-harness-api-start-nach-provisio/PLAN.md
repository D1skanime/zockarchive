---
quick_id: 261202-w5w
title: Phase-56-Harness API-Start nach Provisionierung klassifizieren
status: planned
created: 2026-12-02
---

# Phase-56-Harness API-Start nach Provisionierung klassifizieren

## Befund

Nach `provisioning: pass` läuft der Harness in den ASGI-Startpfad, ohne seine
Stage von `provisioning` zu wechseln. Ein Fehler vor dem Protokoll wurde daher
irreführend als `provisioning-unknown` ausgegeben. Cleanup ist erfolgreich.

## Plan

1. ASGI-Start und Transfer-Limiter-Prüfung als getrennte, redigierte Stufen
   markieren.
2. Ausnahmebelege auf Kategorie, Typ und kontrollierten Marker begrenzen und
   nur bis zur konkreten Ursache reproduzieren.
3. Nur den isolierten Harness anpassen, statisch prüfen und committen. Kein
   >4-GiB-Download, keine Testsuite, kein Browser, keine Produktion oder NAS.
