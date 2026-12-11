---
id: 261211-learning-link-legacy-reasons
type: quick
status: complete
---

# Rückwärtskompatible Lernlink-Gründe

## Befund

Links, die vor dem Reason-Code-Vertrag materialisiert wurden, enthalten noch
den deutschen Freitext. Der neue API-Vertrag gab ihn unverändert aus; die
englische Einstellungsansicht zeigte ihn daher weiterhin deutsch.

## Plan

1. Den bekannten historischen Materialisierungswert am Backend-Rand auf den
   stabilen Reason-Code normalisieren, ohne Link, Rechte, Pagination oder
   Widerruf zu verändern.
2. Die Frontend-Ausgabe nur bekannte Reason-Codes übersetzen lassen und
   unbekannte Werte als Text behandeln.
3. Typecheck/Build ausführen. Die erhaltene UAT-Linkzeile bleibt unverändert;
   die erneute Browserprüfung ist menschliche Live-UAT.
