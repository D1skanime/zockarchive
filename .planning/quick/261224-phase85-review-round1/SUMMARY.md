---
title: Repair Phase 85 independent-review findings
status: complete
date: 2026-12-24
---

# Phase 85 independent-review repair

## Result

All three reported findings were confirmed in the source and repaired without
changing or executing tests.

- Direct top-level GB, GBC, and GBA source files again retain their established
  extension-agnostic eligibility for ScreenScraper hash lookup. Only the new
  direct folder-member path is restricted to cartridge extensions, so archives
  such as ZIP and 7z are not discarded before a provider request.
- Learning decisions now retain one provider-qualified exact target per
  provider. Scan consumers can reapply compatible confirmed IGDB,
  ScreenScraper, and LaunchBox identifiers independently. Multiple conflicting
  IDs within one provider still fail open, and the historic unqualified target
  remains ambiguous when more than one provider is present.
- A semantically valid withdrawal from a later generation in the same catalog
  namespace remains effective when an earlier generation is activated or
  rolled back. Only valid tombstones participate; unrelated historical
  namespaces, conflicts, and malformed withdrawal records cannot suppress
  evidence.

The affected catalog and backend architecture documentation now describes the
effective withdrawal projection and rollback boundary.

## Verification

- Ran bytecode-isolated `compileall` for every changed backend package.
- Ran scoped `trunk check` for all changed production and documentation files.
- Ran `git diff --check`.
- Confirmed the four previously limited runtime modules remain at 354, 429,
  292, and 325 lines respectively, all below the 450-line gate.

No tests were created or executed. No provider, database, Docker, Portainer,
NAS, deployment, merge, push, or release action occurred. Browser inspection
was not performed because this project's binding pre-UAT rule assigns browser
UAT to the human and prohibits an agent browser harness or browser check.
