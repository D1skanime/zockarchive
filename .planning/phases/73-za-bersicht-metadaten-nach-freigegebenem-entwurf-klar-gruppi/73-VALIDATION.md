---
phase: 73
slug: za-bersicht-metadaten-nach-freigegebenem-entwurf-klar-gruppi
status: approved
nyquist_compliant: false
wave_0_complete: true
created: 2026-12-13
---

# Phase 73 - Validation Strategy

> This pre-UAT UI phase uses the explicitly approved static validation path.
> New tests, Storybook stories, browser automation, fixtures, containers, and
> a full test suite are prohibited until Root has accepted live UAT.

## Static Validation Infrastructure

| Property | Value |
|---|---|
| Framework | Existing Vue/Vite static tooling only |
| Config file | `frontend/package.json`, `trunk.yaml` |
| Typecheck | `cd frontend && npm run typecheck` |
| Lint / format | `trunk fmt && trunk check` |
| Production build | `cd frontend && npm run build` |
| Full suite | Deferred until explicit post-UAT authorization |

## Sampling Rate

- After the implementation wave, run typecheck, scoped repository lint/format,
  production build, and a scoped diff inspection exactly once.
- Do not run browser checks, any Vitest command, Storybook, or a complete
  regression suite in this phase.
- Root performs the live browser matrix on the job branch after the static
  gate, using existing data only.

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Secure behavior | Validation | Command | Status |
|---|---:|---:|---|---|---|---|---|
| 73-01-01 | 01 | 1 | CONTEXT-73 | Existing metadata remains client-local and no API/data mutation is introduced. | Type safety | `cd frontend && npm run typecheck` | pending |
| 73-01-02 | 01 | 1 | CONTEXT-73 | v2 tokens, component syntax, and locale edits meet repository checks. | Static lint | `trunk fmt && trunk check` | pending |
| 73-01-03 | 01 | 1 | CONTEXT-73 | The production bundle compiles the changed Overview-only surface. | Production build | `cd frontend && npm run build` | pending |
| 73-01-04 | 01 | 1 | CONTEXT-73 | Scope excludes header, Hero, media, other tabs, navigation, downloads, tests, and providers. | Intentional review | `git diff --check` plus scoped diff inspection | pending |

## Wave 0 Requirements

Existing static tooling covers this phase. No test infrastructure is created
before UAT by explicit project decision.

## Manual-Only Verifications

| Behavior | Requirement | Why manual | Root UAT instructions |
|---|---|---|---|
| Group readability, wrapping, disclosure, and unchanged nearby surfaces across desktop/tablet/mobile | CONTEXT-73 | Project rules reserve browser validation for Root live UAT. | Use existing metadata-rich and metadata-sparse games. Confirm all four groups, accessible additional ratings, no clipping, and no changes outside Overview metadata. |

## Validation Sign-Off

- [x] Pre-UAT validation is intentionally static-only under the job rules.
- [x] No test or browser command is a dependency of this phase.
- [x] Root live UAT owns behavioral acceptance.
- [x] `nyquist_compliant: false` accurately records the mandated deferred test path.

**Approval:** approved 2026-12-13
