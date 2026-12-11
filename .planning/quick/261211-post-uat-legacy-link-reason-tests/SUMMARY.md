---
id: 261211-post-uat-legacy-link-reason-tests
type: quick
status: complete
---

# Post-UAT-Verträge für alte Lernlink-Gründe

Direkte Tests decken den bestehenden API-Rand und den reinen Reason-Mapper ab:
Ein gespeicherter deutscher Altwert wird als stabiler Code ausgeliefert, ohne
die gespeicherte Evidenz zu verändern. Ein unbekannter gespeicherter Wert bleibt
unverändert, damit die Oberfläche ihn sichtbar anzeigen kann statt ihn als
Übersetzungsschlüssel zu behandeln.

`backend/tests/endpoints/test_metadata_learning.py` bestand mit 5 Fällen in
der isolierten Datenbank-Harness. `frontend/src/v2/components/MatchRom/types.test.ts`
bestand mit 14 Fällen. Es liefen keine Browser-, Klick-, Snapshot- oder
Vollregressionstests; Produktcode und die UAT-Ressourcen blieben unverändert.
