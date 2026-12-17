---
status: complete
job_id: 261214-67de
phase_dir: .planning/phases/75-za-standarddownload-unver-nderter-originaldateien-http-wiede
---

# Correct Quality Gate round 3

## Goal

Correct the two new Quality Gate findings without reducing test coverage or
starting a test suite.

## Steps

1. Import the original-file HTTP header builder from the focused module created
   during the delivery split, rather than from its former facade.
2. Rename the reset-password route identity constant while preserving the
   existing public route name and URL, so the secret scanner no longer treats
   the identifier as a credential declaration.
3. Run only focused lint/type validation, record the outcome in the quick
   summary and project state, then commit the implementation and artifacts.

## Scope

No route behavior, authentication policy, tests, browser checks, external
services, or UAT resources are changed.
