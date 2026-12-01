---
status: complete
job_id: 261129-008b
verification: typecheck-build-scoped-lint-import-smoke
---

# Scan start recovery and selection activator summary

## Cause and correction

Read-only diagnosis found operation `85c425eb-45f4-41d7-b9b3-5c4c25a197a4`
in `blocked/source_unverifiable` while `ScanExecutionSlot` still referenced
it. The operation's completed scan work had cleared its lease and dispatch
claim, but `_release()` only freed terminal states. A new `/scan-operations`
submission was therefore rejected as already active.

Blocked operations now release the slot. The periodic reconciliation also
repairs pre-existing blocked rows that have neither a lease nor a dispatch
claim. Interrupted operations retain their slot until the existing worker-exit
fence confirms recovery safety, so the change cannot permit a concurrent scan.
The frontend now treats only a server-confirmed active operation as a start
fence. A restored blocked result remains visible with its failure cause but no
longer disables a correctly available new scan.

The shared ZASelect activator now opens from the chevron as well as its text
and empty surface. Clear and per-chip remove controls remain separate,
stop propagation, and are keyboard reachable. The Scan platform and metadata
provider selectors opt into named, wrapped chips; this renders every selected
name rather than replacing unseen selections with an overflow count.

## Verification

- `npm run typecheck` passed.
- `npm run build` passed. Existing CSS `:deep` and dependency `eval` warnings
  were reported by the bundler; neither originates in this task.
- Scoped `trunk fmt` and `trunk check` passed for changed backend, frontend,
  and documentation files.
- Backend import smoke passed in the existing `pgdp-dev` container. The local
  shell smoke was intentionally not used because it lacks the required runtime
  auth-key configuration.
- No tests were added or run, and no browser, NAS scan, provider request,
  database reset, Redis reset, or execution-slot reset was performed, per the
  pre-UAT rules.
- Independent diff review found and the implementation resolved: unsafe
  interrupted-slot release, hidden wrapped-chip names, keyboard-inaccessible
  remove/clear controls, stale blocked snapshot gating, and an overbroad
  worker-fence documentation claim. The re-review reported no remaining
  blocking code defect.

## UAT

- On `/scan`, confirm the earlier blocked operation reports its cause rather
  than silently preventing a new scan, then confirm a new permitted scan can
  be submitted once no server-active operation exists. Verify a repeated click
  does not create a second operation.
- Select only PlayStation 3, then start a scan and confirm the request remains
  scoped to that platform. Add and remove a second platform, then use All and
  reset.
- For platform and metadata-provider selectors, use text, blank activator
  area, chevron, and keyboard to open the menu. Confirm named selections wrap
  on desktop and mobile, and clear/remove does not reopen the menu.
- Confirm the same flows after scrolling the Scan page. A real scan's worker
  completion remains human UAT, not proven by request acceptance.

## Remaining scope

This quick task repairs only the rejected Scan workflow. The extended
large-file decomposition in Phase 54 remains open and is not represented as
completed here.
