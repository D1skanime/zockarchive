---
phase: 96
plan: quick-270102-iro
type: execute
wave: 1
depends_on: []
files_modified:
  - backend/handler/scan_folder_resume.py
  - backend/handler/scan_folder_write_guard.py
  - backend/tools/za_catalog_source_uat_scenario.py
  - .planning/phases/96-za-katalogschutz-paket-2-spieleintr-ge-scan-quellen-und-inse/96-UAT-HANDOFF.md
autonomous: true
requirements: [CAT2-01, CAT2-02]
must_haves:
  truths:
    - Resume handles multiple reusable entries in one transaction while preserving canonical lock order and revalidating each current ROM and source after waiting.
    - Both open commit races demonstrate the actual matching source lock and compare post-commit state without weakening assertions.
  artifacts:
    - path: backend/handler/scan_folder_resume.py
      provides: Safe batch resume and current evidence validation
    - path: backend/tools/za_catalog_source_uat_scenario.py
      provides: Explicit expected and observed normalized lock-key and mode diagnosis
  key_links:
    - from: backend/handler/scan_folder_resume.py
      to: backend/handler/scan_folder_write_guard.py
      via: Transaction-scoped ordered source locks and ROM evidence validation
---

<objective>
Close job 270102-22d4's two resume review findings and diagnose and resolve the two open isolated quick-scan commit races. Preserve the accepted collection rollback evidence and the existing protection guards.
</objective>

<context>
@.planning/phases/96-za-katalogschutz-paket-2-spieleintr-ge-scan-quellen-und-inse/96-CONTEXT.md
@.planning/phases/96-za-katalogschutz-paket-2-spieleintr-ge-scan-quellen-und-inse/96-UAT-HANDOFF.md
@backend/handler/scan_folder_resume.py
@backend/handler/scan_folder_write_guard.py
@backend/tools/za_catalog_source_uat_scenario.py
</context>

<tasks>

<task type="auto">
  <name>Fix multi-entry resume and post-wait evidence</name>
  <files>backend/handler/scan_folder_resume.py, backend/handler/scan_folder_write_guard.py</files>
  <action>Trace the guard and lock-order contracts, then arrange the full reusable batch's required locks in canonical order within the existing transaction boundary. Do not clear session bookkeeping to bypass ordering. Supply the affected ROM to the guard and re-read and validate current ROM ownership, incarnation and source evidence after waiting; reject stale evidence rather than reusing it. Preserve independent sources and existing conflict semantics. Use small isolated disposable probes for multiple entries and for source or ROM changed while waiting, including an unchanged success case. Do not create permanent tests or run suites.</action>
  <verify><automated>Run the two focused isolated probes and targeted lint/type or syntax checks; record exact commands and observed results in SUMMARY.</automated></verify>
  <done>Multiple entries do not abort due to lock ordering; a changed source or ROM cannot reuse stale evidence, with transaction scope and lock order preserved.</done>
</task>

<task type="auto">
  <name>Diagnose and close the two commit race cases</name>
  <files>backend/tools/za_catalog_source_uat_scenario.py, .planning/phases/96-za-katalogschutz-paket-2-spieleintr-ge-scan-quellen-und-inse/96-UAT-HANDOFF.md, docs/BACKEND_ARCHITECTURE.md</files>
  <action>Inspect actual isolated MariaDB lock data, database representation and fixture identities. Print safe expected and observed normalized requested and held keys, table, index and lock modes before assertion; establish whether fixture, observer or product path is wrong, and correct its cause while retaining a strict assertion that the observed wait is the intended identity fence. Run only overwrite and missing-row commit cases through the real restricted quick scan and compare pre/post IDs, source identities, counts and values. Reuse the independently passed collection rollback evidence unless the fix invalidates it. Update architecture where the runtime contract changes and UAT handoff with exact reproducible commands, expected outcomes and boundaries. No full scan, NAS, shared database, external services, activation, merge or release. Human's accompanying session performs visual/live verification; do not build a browser harness or second instance.</action>
  <verify><automated>Run the existing isolated collection commit scenario for overwrite and missing cases only, then targeted lint and syntax checks and git diff --check. Record the exact commands, outcomes, and any evidence limitations in SUMMARY.</automated></verify>
  <done>Both commit cases have observed intended lock waits and verified post-commit results; accepted rollback is explicitly referenced, and the accompanying session receives a reproducible handoff.</done>
</task>

</tasks>

<verification>
No new permanent tests or test suites before live acceptance. Preserve all existing evidence unaffected by the changes. Inspect intended diff and status before the German commit; no secrets or resolved environment values in evidence.
</verification>

<output>Create SUMMARY.md in this quick-task directory and update the quick-task state entry.</output>
