---
task: 261230-ud7
status: incomplete
---
# Single-file scan conflict diagnosis

The scan client previously presented every HTTP 409 for a request with an
inventory reference as stale inventory. It now shows that message only for the
backend detail `inventory_refresh_required`. Other conflicts retain the generic
failure path and do not invalidate the displayed inventory.

The inventory endpoint turns a file selection into its parent directory plus
the exact file. The operation request preserves the exact file path and the
operation admission derives the same parent and validates candidate membership.
The reported Dev access log confirms two 409 responses but does not contain
their response details. Their actual cause therefore remains unproven.

An isolated FastAPI probe used the real SQLite inventory and candidate tables,
the real inventory engine, request schema and admission logic, with a mocked
read-only mapping and real files at the two reported relative paths. Each
preview showed exactly one flat candidate and HTTP admission returned 202 for
both unchanged scopes. A replacement route invoked the real operation
repository against the same isolated SQLite database without dispatching a
worker. Replaying an identical request returned 202; changing its payload under
the same request key returned 409 `request_payload_conflict`, and a new request
while the slot was occupied returned 409 `scan_already_active`. No real
NAS, providers or scans were used. Probe: `$TMPDIR/uat409_real_probe.py`.

ESLint for the changed composable passed. A frontend typecheck exhausted the
default Node heap; the coordinating agent owns the final build checks. No new
tests were added or run before UAT. Documentation describes no new API or
workflow; the UI now respects the existing server error detail.

The original 409 requires its response detail or an exact Dev reproduction;
this quick task does not claim the reported scan-start issue is fixed. On the
next bounded Dev check retain the precise response `detail`, request key and
whether an operation is active. Do not copy cookies, headers or credentials.

## Follow-up: distinguish conflicts in the interface

The folder panel now distinguishes an active scan, a request key reused with
different options, an invalid scan command and an inventory needing refresh.
Only these explicitly mapped codes are shown; unknown response details use the
generic failure path. The scan adapter no longer silently substitutes another
active operation after the server rejects a new request. The inventory message
does not claim source files necessarily changed. Folder panel stories cover the
additional visible conflict states. All locale keys are present and sorted;
the previously missing deferred-subtree text was translated in 16 locales.
The focused ESLint run had no errors (the component retains pre-existing style
warnings), and the frontend typecheck passed with a 4 GiB Node heap. No browser
or new tests were run. The original Dev response detail remains unknown.
