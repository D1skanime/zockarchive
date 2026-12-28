---
quick_id: 261228-k9m
status: complete
completed: 2026-12-28
commit: 0378a7e49f9a4ab02b96224c1db0395243af1c4e
---

# Phase 89 smoke case contract and 100k preflight summary

The seed defect was in fixture materialization, not product resolver behavior:
the earlier seed inserted active original confirmation rows for revoked evidence
and an exact link for the candidate input. Rebuild correctly projected those
active rows, causing the three exact results. The corrected fixture marks the
original revoked event inactive and uses two separate candidate-evidence
contexts that share only the candidate identity, never the input's exact key.

The foreground isolated smoke measured immutable main
`44262e34b8caf1276f7f41c1001469d564c5172a` and branch
`0378a7e49f9a4ab02b96224c1db0395243af1c4e`. On both, the exact case had one
exact link, the candidate case had two candidates and no exact link, and the
retracted and miss cases had zero links and candidates. All case contracts and
owned-resource cleanup were confirmed.

The `--scale 100k` foreground invocation was a preflight only. It started no
services or workload and found 1,511,989,248 free Docker bytes against a
652,800,000,000-byte conservative budget. It is therefore not ready; 100k and
500k remain OPEN and unexecuted. No tests, browser automation, provider call,
NAS scan, persistent service access, merge, push or release occurred.
