---
quick_id: 261217-u2l
status: complete
---

# Diagnose the Vitest process exit mismatch

## Goal

Establish why the frontend Vitest JSON report records 1923 passing tests while
the runner sidecar returns exit code 1. Preserve valid focused evidence and
change only the responsible project or central ki-run layer when a concrete
fault is proven.

## Steps

1. Inventory the retained frontend report, sidecar diagnostics, and the
   responsible runner and reporter paths without rerunning the full suite.
2. Reproduce or inspect the narrow process path needed to identify unhandled
   errors, reporter failures, or an orchestration exit propagation defect.
3. Apply and verify a minimal evidence-preserving correction, or record the
   exact central ki-run file and Root handoff when the project is not at fault.

## Result

The mismatch is a central diagnostic-evidence gap, not a ZockArchive product
failure. The retained JSON report and its process receipt are authentic, but
the JSON reporter omits Vitest unhandled errors while Vitest uses those errors
to set exit code 1. The runner correctly blocks rather than accepting that
exit code; it must persist a human-readable reporter alongside the JSON report
before a future run can identify the original unhandled error.
