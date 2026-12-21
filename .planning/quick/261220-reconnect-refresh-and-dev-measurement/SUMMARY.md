---
quick_id: 261220-reconnect-refresh-and-dev-measurement
job_id: "261220-881c"
phase_dir: ".planning/phases/80-za-stabile-verbindungsueberwachung-und-langsame-antworten-un"
status: complete
date: 2026-12-20
---

# Confirmed recovery refresh and Dev media measurement - Summary

The central connection coordinator now distinguishes a confirmed outage from
ordinary online evidence. Only the first successful heartbeat after two current
failed probes clears that outage and refreshes the existing config and current
user stores once. It does not reload the document, so route, selection, dialog,
and draft state remain in the SPA. Existing 401, 403, and setup handling remain
in their API and route owners.

The approved local Dev run used an existing UAT login file without retaining
credentials. A temporary 4.3 MB owned image was created and removed for each
run because the Dev catalog had no suitable artwork. The fixed twelve-request
matrix returned HTTP 200 throughout. Before the route change, controls alone
took 117 ms and controls concurrent with three media reads took 219 to 235 ms.
The parent owned-media endpoint had read the entire file synchronously in the
async handler. It now yields 256 KiB authorized chunks through the existing
Starlette iterator path. The after run kept all controls and media reads
successful, with mixed controls at 208 to 213 ms. The local Dev difference is
small and does not justify worker, proxy, timeout, Portainer, NAS, or storage
configuration changes.

The Dev stack was prepared through the central Portainer adapter. Desktop and
mobile browser checks logged in, opened an existing game, and selected its
Media tab. The checks retained the route without a navigation reload. The
temporary measurement and browser artifacts remain under the job TMPDIR only.

Verification passed: Python compilation with a temporary bytecode cache,
frontend typecheck, frontend production build, focused Trunk check, and
`git diff --check`. No tests or test suites were added or run before Live-UAT.

## UAT handoff

### New or changed

- Desktop and mobile: open a game with multiple owned images, switch its Media
  sections and hero artwork, and confirm controls remain responsive while the
  images load.
- Desktop and mobile: keep a selection, dialog, or unsaved input open, restart
  the Dev backend through the approved operator path, wait for the offline
  notice and recovery, then confirm config and current-user dependent UI are
  current without a page reload or lost local work.
- Confirm an expired session still follows the normal login path after recovery.

### Rewired, must look unchanged

- Desktop and mobile: existing parent owned-media content has the same image,
  MIME/download behavior, inline display, and authorization boundary; only its
  server-side delivery is chunked.
