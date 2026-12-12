---
quick_id: 261211-wb7
title: Enable conservative generalization from confirmed positive learning contexts
status: complete
completed: 2026-12-11
---

# Positive-context generalization summary

## Delivered

- The local ranker now builds a deterministic positive-evidence profile once it
  has at least two distinct, explicit confirmation feature vectors. Explicit
  replacement evidence retains its existing logistic path; no rejected search
  alternatives or synthetic negatives are recorded.
- Candidate retrieval indexes the canonical original context alongside the
  selected provider title. This lets independently confirmed, genuinely
  competing provider targets be compared within the existing platform-local,
  bounded candidate set. Existing sequel, edition, serial, region, language,
  platform, evidence-count and rank-separation guards remain in force.
- A learner-version change rebuilds only derived projection/model state from
  active retained confirmations on the next scan. It never writes a learning
  label or changes a manual ROM assignment.
- The retained isolated UAT guide documents the positive-evidence threshold,
  held-out ROM14 scan, targeted unmatch, and optional staged-only independent
  contexts. Two additional valid ZIP fixtures exist only in the retained UAT
  staging directory and are not scanned or labelled.

## Verification

- A local, isolated model/provider probe confirmed that two independent
  positive contexts rank the held-out target above a confirmed conflicting
  sequel target; a single context remains neutral and original-context tokens
  retrieve the genuine comparison target.
- `compileall -q handler/metadata/learning` and the scoped `trunk check` on
  the changed learning and architecture files passed.
- The retained app was reloaded without resetting its database, Valkey,
  account, cookies, fixtures or learning events and returned HTTP 200.
- Desktop and mobile login pages were visually loaded. No authentication
  credentials were available to the agent, so no UI confirmation, label write,
  scan result or protected UAT state was changed.

## UAT handoff

The human should rescan the already unconfirmed ROM14 after login, inspect the
conservative LaunchBox suggestion, then unmatch exactly one required 720301
context and rescan ROM14 to confirm it returns to open. The detailed sequence
is in the retained job-local UAT guide.
