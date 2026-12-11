---
id: 261211-regression-manifest-drift
type: quick
status: blocked
---

# Harness-Fix, Commit blockiert

Die Analyse bestätigt die Dateilistendrift zwischen unterbrochenen
Pytest-Shards. Im separaten Repository `/home/d1sk/ki-run` wurden ausschließlich
der Harness und seine direkten Tests geändert:

- Das anfängliche Pytest-Dateimanifest bleibt über Unterbrechungen stabil;
  hinzugekommene Dateien werden als offene Deltas behandelt.
- Neue Node-IDs werden als offene Deltas geplant; verschwundene bereits
  belegte Node-IDs blockieren die Wiederverwendung.
- Fehlende Shards verwenden das gespeicherte Manifest statt einer neu
  modulo-verschobenen Dateiliste. Prozessquittungen bleiben Voraussetzung für
  wiederverwendete Nachweise.

`uv run python -m unittest tests.test_regression_tests tests.test_targeted_tests`
liefert 35 grüne Harness-Tests. ZA-Produktcode, Job-Checkpoints und die
UAT-Ressourcen wurden nicht geändert.

Der separate Commit ist noch nicht möglich: `/home/d1sk/ki-run/.git` erlaubt
keine `index.lock`.
