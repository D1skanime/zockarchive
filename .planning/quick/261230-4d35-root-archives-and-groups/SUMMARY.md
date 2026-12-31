---
type: quick
job: 261230-4d35
phase: 93
---

# Direkte Archive und Dateigruppen im Inventar

ZIP- und 7z-Archive qualifizierter Cartridge-Plattformen bleiben jeweils ein Scannerquelleneintrag; ihre Mitglieder werden vom Inventar nicht aufgeteilt. Eine vollständige direkte Descriptorgruppe am Plattformroot wird als ein `grouped`-Kandidat mit führendem Descriptor und allen direkten Mitgliedern erfasst. Einzelne plattformqualifizierte Installer bzw. Disc-Images am Root werden nur freigegeben, wenn sie der einzige beobachtete Eintrag sind. Mehrere Disc-Images, erkennbare Mehrdisc-Dateien und gemischte Installer-/Nutzdaten bleiben ungeteilt beziehungsweise prüfbedürftig. Die Inventarklassifikator-Version ist 3.

Isolierte Strukturproben waren erfolgreich für reine und gemischte GB-ZIP/7z-Bestände, einzelne PC-/PS3-/PS2-/NGC-Root-Dateien, eine Root-CUE/BIN-Gruppe sowie Mehrdisc- und Mischschutz. Der Gruppennachweis verwendete simulierte Descriptorbelege und ersetzt keine Scanner-End-to-End- oder NAS-Abnahme. Python-Kompilierung, `git diff --check` und gezielter Trunk-Check waren erfolgreich. Keine neuen Tests, Testsuiten, NAS- oder Netzwerkzugriffe.
