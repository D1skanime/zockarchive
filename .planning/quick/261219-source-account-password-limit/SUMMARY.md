---
quick_id: 261219-source-account-password-limit
title: Passwortversuche nach Quelle und Konto begrenzen
status: complete
completed: 2026-12-19
---

# Getrennte Passwortversuchsgrenzen umgesetzt

Der Review-Befund war zutreffend. Der Redis-Limiter führt nun unabhängige,
gehashte Zähler für Konto und Quelle. Acht Fehlversuche eines Kontos oder
vierzig aus einer Quelle innerhalb von fünf Minuten führen zu HTTP 429 mit
Retry-After. Ein erfolgreicher Login setzt nur das Konto zurück, damit ein
NAT-Teilnehmer nicht die Quellengrenze für andere zurücksetzt. Syntax und
gezieltes Trunk sind grün; es wurden keine Tests gestartet.
