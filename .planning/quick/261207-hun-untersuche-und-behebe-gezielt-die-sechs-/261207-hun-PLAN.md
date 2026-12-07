---
quick_id: 261207-hun
title: Behebe die sechs gezielten Regressionsfehler und löse die Auswertungsblockaden auf
status: blocked
job_id: 261206-b825
---

# Quick Task: Gezielte Regressionserholung ohne Vollneustart

Die vorhandenen Nachweise bleiben unverändert. 5534 bestandene Backend-Fälle
und die bereits bestandenen Gate-Schritte werden übernommen. Nur die sechs in
`regression/state.json` geführten Fehlkennungen, der konkrete Vitest-Befund
und die Auswertungsblockaden werden bearbeitet und anschließend gezielt
wiederholt.

## Evidenzinventar vor der Umsetzung

- `gate-08-full/pytest-mariadb.log` und die JUnit-Dateien der Shards 5/6
  ordnen die sechs echten Fehler zu: eine deterministische Rang-Erwartung in
  `test_provider_media_inventory.py`, drei veraltete Monkeypatch-Ziele nach
  der Auslagerung nach `provider_media_refresh.py`, eine Logo-Snapshot-
  Erwartung und der gleiche veraltete Monkeypatch im Suppressionstest.
- Der rohe Vitest-Bericht weist genau einen Produkt-Testfehler aus:
  `frontend/src/v2/components/GameDetails/MediaTab.test.ts`, dessen erwartete
  Tab-Anzahl noch sieben statt der durch den Logos-Reiter vorhandenen acht
  beträgt. Die Auswertung meldete stattdessen unspezifisch „Unsichere
  Vitest-Testdatei“, weil `ki-run/ki/regression_reports.py::vitest_cases`
  ausschließlich `src/` als sicheren relativen Testpfad akzeptiert, der
  Bericht jedoch auch sichere projektrelative `test/`- und `scripts/`-Dateien
  enthält.
- Der JUnit-Abgleich identifiziert die zehn historischen Skips: sieben
  `tests/endpoints/roms/test_files.py::test_delete_rom_file_*` mit Grund
  „Superseded by bounded external denial matrix“,
  `TestExtractCHDHash::test_extract_chd_hash_permission_error` und die zwei
  RVZ-Fixture-Fälle. Die sieben „Superseded“-Zeilen sind JUnit-Skips, keine
  weiteren echten Fehler.

<tasks>

<task type="auto">
  <name>Task 1: Testverträge an die ausgelagerte Medienimplementierung und den Logos-Reiter angleichen</name>
  <files>backend/tests/handler/database/test_provider_media_inventory.py, backend/tests/handler/metadata/test_rom_media.py, backend/tests/handler/test_provider_media_suppression.py, frontend/src/v2/components/GameDetails/MediaTab.test.ts</files>
  <action>Die vier gezielt fehlgeschlagenen Backend-Testbereiche korrigieren, ohne Assertions abzuschwächen: für die Admission einen numerischen kontrollierten Chooser verwenden, damit die Auswahlabsicht unabhängig von lexikografischen Bytewerten geprüft wird; die Download-Doubles gegen den tatsächlichen Eigentümer `handler.metadata.provider_media_refresh._download_provider_image` patchen; die IGDB-Snapshot-Erwartung anhand des rollengetrennten Logo-Vertrags prüfen und nur dann anpassen, wenn die persistierte Normalisierung das leere Logo-Feld absichtlich nicht speichert. Den MediaTab-Test auf acht Tabs und die durch den Logos-Reiter verschobenen Indizes aktualisieren und die vorhandenen ARIA-/Query-State-Assertions beibehalten. Keine neuen Skips, keine gelockerten Fehlerpfade und keine Änderung am Produktcode als bloße Testumgehung.</action>
  <verify><automated>Gezielt die vier betroffenen Backend-Testdateien über den vorgesehenen MariaDB-Harness sowie `frontend/src/v2/components/GameDetails/MediaTab.test.ts` mit Vitest ausführen; alle ausgewählten Fälle sind grün.</automated></verify>
  <done>Alle sechs `fail_keys` bestehen erneut, und der MediaTab-Test prüft den tatsächlich sichtbaren Logos-Reiter statt einer veralteten Tab-Anzahl.</done>
</task>

<task type="auto">
  <name>Task 2: Sichere Vitest-Pfadzuordnung im zuständigen ki-run-Parser begrenzen und prüfen</name>
  <files>/home/d1sk/ki-run/ki/regression_reports.py, /home/d1sk/ki-run/tests/test_regression.py</files>
  <action>Im zuständigen ki-run-Bereich eine minimale, weiterhin traversal-sichere Normalisierung ergänzen: ausschließlich bekannte projektrelative Vitest-Wurzeln `src/`, `test/` und `scripts/` akzeptieren, absolute Checkout-Präfixe zu diesen Wurzeln normalisieren und weiterhin Pfade mit `..`, leere Suites oder unvollständige Zählungen ablehnen. Einen Parser-Test mit einem gemischten Vitest-Bericht ergänzen, der `scripts/`, `test/` und `src/` annimmt, sowie einen Negativfall für unsichere Pfade. Keinen ZA-Produkt-Workaround bauen; falls der ki-run-Arbeitsbereich getrennte Commit-Regeln erzwingt, dessen minimalen Commit und Referenz im Quick-Summary dokumentieren.</action>
  <verify><automated>Nur die betroffenen ki-run-Parser-Tests und den vorhandenen rohen Vitest-Bericht gegen `vitest_cases` ausführen; der Bericht liefert individuelle Fälle und den echten `MediaTab.test.ts`-Fehler statt einer Auswertungsblockade.</automated></verify>
  <done>Die Pfadvalidierung bleibt eng, erkennt aber alle sicheren Testwurzeln im vorhandenen Vitest-Bericht; die Frontend-Wiederaufnahme kann ausschließlich den offen gemeldeten Test ausführen.</done>
</task>

<task type="auto">
  <name>Task 3: Skip-Provenienz festhalten und nur offene Testkennungen wiederholen</name>
  <files>.planning/quick/261207-hun-untersuche-und-behebe-gezielt-die-sechs-/261207-hun-SUMMARY.md, .planning/STATE.md</files>
  <action>Die zehn konkreten JUnit-Skip-IDs samt Gründen im Summary festhalten und die sieben „Superseded“-Logzeilen ausdrücklich als bereits zugeordnete Skips dokumentieren. Die korrigierten sechs Backend-Kennungen und den einzigen echten Vitest-Fall gezielt wiederholen; keine bestanden gemeldeten Shards, keine Vollsuite und keine historische Skip-Prüfung ohne Notwendigkeit erneut starten. Bestehende `gate-08-full`- und `regression/`-Dateien weder löschen noch zurücksetzen. Ergebnis, Commit-IDs und verbleibende Grenzen präzise in Summary und Quick-Tasks-Tabelle von STATE dokumentieren.</action>
  <verify><automated>Die gezielten Wiederholungen enthalten nur die sechs Backend-Fail-IDs beziehungsweise `MediaTab.test.ts`; `git diff --check` ist grün.</automated></verify>
  <done>Die Wiederaufnahme verfügt über prüfbare Skip-Identitäten, alle zuvor offenen echten Fehlkennungen haben aktuelle zielgenaue Evidenz und bereits bestandene Regressionsergebnisse bleiben unangetastet.</done>
</task>

</tasks>

<verification>
- Bestehende Evidenzpfade und Prüfsummen unangetastet lassen.
- Keine vollständige Backend- oder Frontend-Regression ausführen.
- Nicht die Auswertung als bestanden melden, bevor der rohe Vitest-Bericht und
  die zehn JUnit-Skips erneut eindeutig zugeordnet sind.
</verification>

<success_criteria>
- Sechs vorhandene Backend-`fail_keys` und der eine echte Vitest-Fall sind
  gezielt nachgeprüft und grün.
- Die zehn historischen Skips sind einzeln durch JUnit belegt; keine Skip-Zeile
  wird als bestandener oder zusätzlicher fehlgeschlagener Test umgedeutet.
- Die Vitest-Pfadvalidierung bleibt sicher und blockiert keine bekannten
  projektrelativen Testwurzeln mehr.
</success_criteria>

## Execution result

Task 1 and the targeted part of Task 3 completed. The six named backend node
IDs passed in the disposable MariaDB target, and the one affected Vitest file
passed. Task 2 is blocked outside this repository: the responsible
`ki-run/ki/regression_reports.py::vitest_cases` accepts only `src/`, rejecting
valid `test/` and `scripts/` suites. No ZockArchive product workaround was
added.

## Resumed runner follow-up

The parser maintenance now accepts the existing raw Vitest JSON and identifies
1,886 passes plus the exact failed `MediaTab.test.ts` identity. The remaining
minimal runner change belongs in `ki-run/ki/regression.py::correctable_test_files`:
decode an open Vitest identity, revalidate its path with `vitest_path`, and
return `frontend/<path>` alongside the existing Python mapping. This permits
only the exact corrected frontend test file to retain unrelated passing
evidence. The workspace denied writes to `/home/d1sk/ki-run`, so this follow-up
and the dependent durable checkpoint import could not be applied here.
