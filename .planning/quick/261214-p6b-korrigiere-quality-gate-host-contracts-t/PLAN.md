---
status: complete
job_id: 261214-67de
phase_dir: .planning/phases/75-za-standarddownload-unver-nderter-originaldateien-http-wiede
---

# Quality-Gate Runde 2 korrigieren

## Ziel

Die neuen Host-Contract- und Typecheck-Fehler der Standarddownload-Phase
korrigieren, ohne Tests abzuschwaechen oder neue Tests anzulegen.

## Schritte

1. Die beabsichtigten, in Phase 75 eingefuehrten Frontend-Paket-Fingerprints
   im Phase-38-Host-Contract auf die aktuelle kanonische Paketmetadatenbasis
   aktualisieren.
2. Die bestehenden Scan- und Manifest-Testfixtures an die bereits generierten
   API-Vertraege angleichen.
3. Die durch Phase 75 gewachsenen Produktionsmodule nach Verantwortlichkeit
   unter die Zeilengrenze zerlegen, ohne den historischen Enhanced-Queue-Block
   auszubauen.
4. Nur `npm run typecheck`, gezielte Compile/Lint/Diff-Pruefungen und den
   einzelnen Host-Contract-Auftrag ausfuehren, danach Quick-Summary und State
   aktualisieren und committen.

## Abgrenzung

Keine neue Testsuite, keine Browser- oder Docker-Pruefung, keine externen
Dienste und keine Aenderung an bestehender Teststrenge.
