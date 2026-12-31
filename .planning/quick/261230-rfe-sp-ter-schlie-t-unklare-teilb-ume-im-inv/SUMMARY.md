---
task: 261230-rfe
status: complete
---

# Später: laufgebundener Ausschluss

Ein zurückgestellter Strukturfall schließt seinen gesamten Teilbaum aus dem
aktuellen Inventar aus. Die Markierung wird in begrenzten Seiten gespeichert;
Fortsetzung validiert unabhängige Geschwister erneut und gibt nur diese frei.
Ein neues Inventar prüft die Struktur erneut. Die bestehende Scanbindung
verhindert den Missing-Abgleich auch bei diesem partiellen Umfang. Das UI
behält den Lauf und zeigt die Ausschlusswirkung; Story `Deferred` ergänzt.

## Nachweise

- Isolierte SQLite- und lokale Dateisystemprobe: unklarer Zweig ausgeschlossen,
  zwei GB-Dateien eines benachbarten Zweigs nach Wiederaufnahme als Kandidaten.
  Keine externe Datenbank, NAS, Provider oder Browser.
- Python-Kompilierung der geänderten Handler erfolgreich.
- Frontend-Typecheck mit `NODE_OPTIONS=--max-old-space-size=6144 npm run typecheck`
  erfolgreich. Ein erster Lauf scheiterte am standardmäßigen Node-Heap.
- Keine neuen Tests oder Testsuiten vor UAT.

## Grenzen

Die Probe verwendet eine lokale SQLite-Sitzung und ruft die Ausschlussfunktion
direkt auf; Authentifizierung, HTTP-Idempotenz, langlebige Recovery-Transaktionen
und menschliche Bedienung sind dadurch nicht nachgewiesen. Letztere gehört zur
Dev-UAT. Die Restmenge wird nur dann freigegeben, wenn ihre Vorfahren fachlich
weiterhin eindeutig als Sammlungen klassifiziert werden können.

## Review-Nachbesserung

Ein nachgewiesenes PS3-Spielkind macht seinen neutralen Zwischenordner auch
bei einem zurückgestellten Geschwister durchlaufbar. Gruppierungsregeln für
Spielmarker, Installer und Deskriptoren behalten Vorrang. Bereits validierte
Fälle erhalten im Review keine verfügbare „Später“-Aktion; Widerruf bleibt
verfügbar. Eine isolierte SQLite-Probe mit tatsächlichem PS3-Marker und
unklarem Geschwister bestätigt, dass das Spiel nach der Fortsetzung erreichbar
bleibt. HTTP und Browser sind weiterhin nicht geprüft.

Beim nächsten Review wurde die allgemeine Wiederaufnahme ergänzt: Eine explizite
Sammlungsentscheidung für einen weiterhin unklaren Vorfahren setzt denselben
Lauf fort und behält dessen Ausschlüsse. Die dauerhafte Verzeichnisentscheidung
bleibt bis zu vollständiger Prüfung vorläufig. Eine isolierte SQLite-Probe mit
echtem CUE/BIN-Gruppenkind und unklarem Geschwister übt den tatsächlichen
Entscheidungshandler samt identischer Wiederholung und weiterer Inventararbeit;
eine separate PS3-Markerprobe bleibt erfolgreich. Kein HTTP oder Browser.
