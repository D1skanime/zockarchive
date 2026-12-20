---
quick_id: 261219-source-account-password-limit
title: Passwortversuche nach Quelle und Konto begrenzen
status: complete
created: 2026-12-19
---

# Getrennte Passwortversuchsgrenzen

## Plan

1. Den Review-Befund prüfen und die kombinierte Quelle/Konto-Grenze durch
   unabhängige, gehashte Redis-Zähler ersetzen.
2. Acht Fehlversuche pro Konto und vierzig pro Quelle in fünf Minuten
   dokumentieren, ohne erfolgreiche Anmeldungen anderer NAT-Nutzer zu löschen.
3. Syntax und gezielte Trunk-Prüfung ausführen. Keine Tests starten.

## Verification

- Der Limiter verwendet getrennte `account`- und `source`-Schlüssel.
- Ein Erfolg löscht nur die Konto-Grenze, nie die gemeinsame Quellengrenze.
- Syntax und Trunk sind grün.
