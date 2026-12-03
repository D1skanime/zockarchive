---
quick_id: 261203-s8w
job_id: 261203-eb68
status: complete
---

# UniversalPlatformSlug-Typvertrag korrigieren

## Befund

Nach der Aufteilung des Scanners unterdrücken vier neue PS3-/Windows-Vergleiche
fehlende Enum-Attribute mit `type: ignore[attr-defined]`. Die dynamisch erzeugte
Laufzeit-Enum und ihr statischer Vertrag müssen an jedem Reexport dieselben
Mitglieder sichtbar machen.

## Vorgehen

1. Den Typvertrag von `UniversalPlatformSlug` und seinen öffentlichen Reexport
   prüfen und die Ursache der abweichenden Attributauflösung korrigieren.
2. Die vier Unterdrückungen ohne Verhaltensänderung entfernen.
3. Nur die betroffenen statischen Prüfungen ausführen; keine Testsuite und keine
   Browser-Harness, da die projektweite UAT-Regel dies vor der erneuten Abnahme
   ausschließt.
