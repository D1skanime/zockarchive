---
id: 261211-learning-link-legacy-reasons
type: quick
status: complete
---

# Rückwärtskompatible Lernlink-Gründe

Der API-Vertrag normalisiert den einzigen bekannten historischen deutschen
Lernlink-Grund auf `learned_from_correction`, ohne die gespeicherte Linkzeile
zu ändern. Die Oberfläche übersetzt nur bekannte Codes; unbekannte Werte
bleiben sichtbarer Text statt als i18n-Key aufgelöst zu werden.

`npm run typecheck` und `npm run build` sind grün. Der Build meldet nur die
bereits bestehenden CSS-`deep`- und Chunkgrößen-Warnungen. Keine Testsuite und
keine Browser-Automation liefen; die vorhandene UAT-Linkzeile bleibt für die
menschliche Sprachwechselprüfung erhalten.
