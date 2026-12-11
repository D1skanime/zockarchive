---
id: 261211-regression-manifest-drift
type: quick
status: blocked
---

# ki-run: stabile Pytest-Manifest-Fortsetzung

## Ursache

Die Pytest-Fortsetzung ließ fehlende Shards von der jeweils aktuellen
Dateisammlung bestimmen. Eine nach einem Unterbruch hinzugefügte Testdatei
verschob dadurch die modulo-basierten Shards und erzeugte Überlappungen mit
bereits belegten Nachweisen.

## Plan

1. Die Drift mit kleinen Harness-Tests für eine neue Datei und eine neue Node-ID
   in einer bereits bekannten Datei reproduzieren.
2. Das anfängliche Dateimanifest dauerhaft speichern, fehlende Shards daraus
   ausführen und neue Dateien/Node-IDs als explizite offene Deltas erfassen.
3. Prozess-, Manifest- und Head-Herkunft bestehender Nachweise weiter prüfen,
   nur die Harness-Tests gezielt ausführen und getrennt committen.

## Grenzen

Kein ZA-Produktcode, keine Änderung vorhandener Checkpoints, keine
UAT-Ressourcen und keine vollständige Regression.

## Blockade

Die Ausführungsumgebung erlaubt nur Schreibzugriff auf den ZA-Checkout und den
Jobbereich. Der ausdrücklich beauftragte Fix benötigt neue Harness-Tests und
eine kleine Änderung im separaten Repository `/home/d1sk/ki-run`; ein
Schreibversuch wird von der Sandbox vor dem Patchen abgewiesen. Bis ein
Schreibzugriff auf genau dieses Repository bereitsteht, bleibt die
Reproduktion/Fix/der getrennte Commit unausführbar.
