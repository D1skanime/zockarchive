---
id: 261211-regression-manifest-drift
type: quick
status: complete
---

# Harness-Fix abgeschlossen

Die Analyse bestätigt die Dateilistendrift zwischen unterbrochenen
Pytest-Shards. Im separaten Repository `/home/d1sk/ki-run` wurden ausschließlich
der Harness und seine direkten Tests geändert:

- Das anfängliche Pytest-Dateimanifest bleibt über Unterbrechungen stabil;
  hinzugekommene Dateien werden als offene Deltas behandelt.
- Neue Node-IDs werden als offene Deltas geplant; verschwundene bereits
  belegte Node-IDs blockieren die Wiederverwendung.
- Fehlende Shards verwenden das gespeicherte SQL-Manifest statt einer neu
  modulo-verschobenen Dateiliste. Die Wiederherstellung prüft Profil, Shard und
  selektierte Dateien gegen den belegten ursprünglichen Slice.
- `tests/` und `tools/tests/` sind als enge Testwurzeln zulässig; Traversal,
  Symlinks, Optionen und nicht vorhandene Dateien bleiben abgewiesen.
- Prozessquittungen inklusive Log-Hash bleiben Voraussetzung für
  wiederverwendete Nachweise.

Der Lifecycle-Test unterbricht nach einem gespeicherten Pass, ergänzt danach
eine Datei und eine Node-ID und belegt, dass nur beide Deltas laufen. Der alte
Pass wird nicht wiederholt.

`uv run python -m unittest tests.test_regression_tests tests.test_targeted_tests`
liefert 38 grüne Harness-Tests. Der getrennte Commit ist
`8e14adc Stabilisiere Pytest-Fortsetzung bei Manifestdrift`. ZA-Produktcode,
Job-Checkpoints und die UAT-Ressourcen wurden nicht geändert.
