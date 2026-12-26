---
title: "Add direct accepted UAT contract tests"
status: complete
date: 2026-12-26
job_id: 261224-3ae8
---

# Quick plan

1. Add direct unit coverage for the typed, deterministic community-evidence
   cache token that keeps lifecycle invalidation separate from generation IDs.
2. Add direct ScreenScraper main-file-selection coverage for folder GB ROMs and
   the retained top-level archive path, without invoking a provider.
3. Run only the new tests and their directly affected learning and
   ScreenScraper test modules, record the evidence, update state, and commit.
