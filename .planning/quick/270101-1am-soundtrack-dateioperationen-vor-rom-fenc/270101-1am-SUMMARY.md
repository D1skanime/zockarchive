---
phase: quick
plan: 270101-1am
subsystem: storage
---

# Soundtrack-Dateioperationen und ROM-Sperre

Die tatsächlichen Schreibendpunkte verwenden den fest gebundenen Descriptor
`legacy_external_storage`. Für ihn verweigert die bestehende Storage-Policy
`SIDECAR_WRITE` und `DELETE` bereits vor Promotion, Dateioperation und
Datenbankmutation. Deshalb ist gegenwärtig keine schreibende Transaktion auf
diesem Pfad erreichbar; das Verhalten bleibt unverändert. Ein zusätzlicher
Fail-closed-Grenzpunkt verhindert die bisher ungesicherte Dateioperation
auch dann, wenn eine spätere Policy einen anderen Descriptor zulässt.

## Nachweis und Grenze

`/tmp/za94-soundtrack-policy.py` ruft die echten POST- und DELETE-Handler mit
dem echten externen Descriptor und echter Policy auf. Beide geben 403 vor
Dateioperation und DB-Mutation zurück. Bei einem künstlichen Owned-Descriptor
lässt die echte Policy die Aktion zu; beide Handler lehnen sie anschließend
mit 503 vor jeder Mutation ab. ROM-Lookup und Berechtigung wurden für
die isolierte Probe ersetzt. Ein Upload- oder Rollback-Konkurrenznachweis ist
für den abgewiesenen Pfad nicht möglich und wurde nicht behauptet. Befehl:
`PYTHONWARNINGS=ignore PYTHONPYCACHEPREFIX=/tmp/za-94-pycache
.venv/bin/python /tmp/za94-soundtrack-policy.py`.

Wird dieser Pfad künftig für Owned Storage freigeschaltet, sind Promotion,
Streaming-Abbruch, Dateipublikation und Cover zusammen mit ROM-Fence und
Datenbanktransaktion erneut zu gestalten und konkurrierend zu prüfen. Der
nachgelagerte historische Code besitzt diesen Nachweis nicht.
