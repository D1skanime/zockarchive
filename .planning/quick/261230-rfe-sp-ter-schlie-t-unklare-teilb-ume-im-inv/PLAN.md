---
task: 261230-rfe
type: quick
status: planned
---

# Später für unklare Teilbäume

1. Den bestehenden Review-, Inventar- und Wiederanlaufvertrag aufnehmen und mit dem parallel arbeitenden Inventar-Executor abstimmen.
2. Eine laufgebundene, idempotente Zurückstellung einführen: der ausgeschlossene Teilbaum erscheint als offener Umfang, seine Nachbarn bleiben nach vollständiger Prüfung scanbar, und unvollständiger Umfang autorisiert keinen Missing-Abgleich. Quellen- und Identitätsgrenzen bleiben unverändert.
3. Den bestehenden UI-Vertrag so anschließen, dass „Später“ tatsächlich speichert und die Vorschau die ausgelassene Teilmenge erklärt. Bestehende Stories bei geändertem sichtbarem Verhalten mitführen.
4. Gezielte isolierte Proben und Typecheck/Lint/Build nach Umfang durchführen; keine neuen Tests, Testsuiten, NAS- oder Netzwerkzugriffe. Ergebnis und Grenzen ehrlich in SUMMARY dokumentieren und gezielt committen.
