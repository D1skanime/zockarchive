---
id: 261211-regression-manifest-drift
type: quick
status: blocked
---

# Blockierter Harness-Fix

Die Analyse bestätigt die Dateilistendrift zwischen unterbrochenen
Pytest-Shards. Der erforderliche Code und seine gezielten Tests gehören in das
separate Repository `/home/d1sk/ki-run`. Diese Ausführungsumgebung verweigert
dort Schreibzugriffe; es wurden weder ZA-Produktcode, Checkpoints noch
UAT-Ressourcen verändert.
