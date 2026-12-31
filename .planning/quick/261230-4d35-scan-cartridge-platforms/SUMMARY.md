---
type: quick
job: 261230-4d35
phase: 93
---

# Plattformgebundene Einzeldateien im Inventar

Inventarklassifikation und Kandidatenausgabe nutzen dieselbe separate Liste für plattformgebundene Cartridge-Dateien. Neben GB/GBC/GBA sind die im Projektgenerator belegten Formate für NES, SNES, N64, NDS, 3DS, Mega Drive, Master System und Game Gear enthalten. Disc-, Archiv- und Installationsformate werden nicht pauschal aufgeteilt; bestehende Descriptor-, Mehrdisc-, PC- und PS3-Prüfungen bleiben bestehen. Die ScreenScraper-Hashauswahl wurde nicht erweitert.

Die Inventarklassifikator-Version ist 2, damit Stände der früheren Regel nicht wiederverwendet werden. Die Aktivierung lokaler Unterordnerentscheidungen berücksichtigt die Version des Inventarlaufs.

Isolierte künstliche Strukturproben für sieben zusätzliche Plattformen sowie Mischdaten, Descriptoren, Mehrdisc, PC und PS3 waren erfolgreich. Die Aktivierung einer Version-2-Entscheidung, Python-Kompilierung, `git diff --check` und gezielter Trunk-Check der betroffenen Backenddateien waren erfolgreich. Keine neuen Tests, Testsuiten, NAS- oder Netzwerkzugriffe.
