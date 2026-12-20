---
phase: 80
slug: za-stabile-verbindungsueberwachung-und-langsame-antworten-un
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-12-20
---

# Phase 80 - Pre-UAT Validation Strategy

This phase is governed by the explicit pre-UAT rule: no new tests, test runs,
browser automation, or browser harnesses. Regression coverage follows only
after human Live-UAT acceptance and a subsequent ki-run instruction.

## Permitted static verification

| Stage | Evidence |
|-------|----------|
| Frontend connection change | `npm run typecheck`, focused Trunk lint/format, `npm run build` |
| Backend change, only if measurements justify it | Python compilation or targeted static lint, then the existing production build gate |
| Measurement report | Finite Dev-only request matrix with redacted timing summaries, no secrets, live providers, production traffic, or browser automation |
| UAT handoff | Root validates the documented desktop/mobile scenarios in the normal Dev environment |

## Deferred regression coverage

After explicit Live-UAT acceptance, add and run direct focused tests for
response-less endpoint evidence, cancellation neutrality, bounded heartbeat
confirmation, recovery without full-page reload, and retained 401/403/setup
semantics. This file intentionally does not create a Wave 0 test task.

## Manual-only pre-UAT verification

| Behavior | Owner | Evidence |
|----------|-------|----------|
| No data loss through a short observed interruption | Root | Live Dev UAT, desktop and mobile |
| Banner/retry behaviour and genuine recovery | Root | Live Dev UAT |
| Media/hero interaction under real UI use | Root | Live Dev UAT, after static gate |
