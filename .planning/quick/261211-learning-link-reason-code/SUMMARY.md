---
id: 261211-learning-link-reason-code
type: quick
status: complete
---

# Lokalisierter Grund für gelernte Verbindungen

Materialisierte Lernlinks speichern nun `learned_from_correction`. Der
Review-Endpunkt liefert den Wert als `reason`; die Einstellungsansicht nutzt
denselben bekannten Reason-Code-Mapper und Locale-Key wie der Zuordnungsdialog.

`npm run typecheck` und `npm run build` sind grün. Der Build meldet nur die
bereits bestehenden CSS-`deep`- und Chunkgrößen-Warnungen. Es liefen keine
Testsuiten und keine Browser-Automation. Die erneute Sichtprüfung bleibt bei
der menschlichen Live-UAT.
