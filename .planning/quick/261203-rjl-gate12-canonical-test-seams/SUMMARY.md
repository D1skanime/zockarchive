---
id: 261203-rjl
status: complete
---

# Gate-12-Testzugriffe auf kanonische Extraktionsmodule umstellen

## Umsetzung

- Scanner-, Provider-, Medien- und Persistenztests patchen jetzt die
  tatsächlichen Eigentümermodule statt die öffentliche `scan_handler`-Fassade.
- Die Manifest-Fixtures enthalten den Beta21-Blockindex, und die
  Response-Fixtures kennzeichnen die Legacy-Archive-Darstellung ausdrücklich.
- Die Manifest-Lebenszyklusassertionen berücksichtigen die bestehende
  Light-Revalidierung beim Erzeugen der unveränderlichen Evidenz.

## Verifikation

- Isolierter MariaDB-Lauf: 86 gezielte Tests bestanden.
- Isolierter MariaDB-Lauf: 213 weitere Gate-12-betroffene Tests bestanden.
- Gate-12-Skip-Prüfung: Die JUnit-Shards enthalten 10 echte `<skipped>`-Fälle.
  Der Gate-Wert 20 entsteht, weil `pytest-mariadb` bei fehlerhaften Shards die
  Pytest-Zusammenfassung einmal aus `ci_target` ausgibt und einmal erneut aus
  dem Evidenz-Log greppt; sein Regex zählt beide Ausgaben. Keine Skip- oder
  xfail-Zeile, Baseline oder Gate-Regel wurde geändert.

## Grenzen

Die vollständige Regression wird weiterhin durch ki-run ausgeführt. Keine
Produktion, kein Release und keine neue Live-UAT wurden ausgelöst.
