# Phase 53: Decomposition Evidence

## Scope and verification boundary

Phase 53 decomposes archive helpers, the filesystem ROM handler, and two v2
primitives without changing their public contracts or product behavior. This
record contains the baseline map from Plan 01 and the final static evidence from
Plan 06. It is not runtime, browser, screenshot, Storybook, or test evidence.

The job policy permits only the commands recorded below before human UAT. No
test command, Vitest, Pytest, Storybook, browser, screenshot, Docker command,
temporary runtime environment, or live service was created or run.

## Final ownership map

- `utils.archives` remains the compatibility facade and source of legacy
  subprocess, timeout, logger, streaming, helper-name, and exception seams.
  `archive_classification`, `archive_readers`, `archive_members`, and `chd`
  are focused private implementation leaves.
- `FSRomsHandler` remains the stable filesystem facade, singleton, typed export,
  archive-reader injection point, storage-policy callback owner, and transfer
  limiter seam. `rom_category`, `rom_scan`, `rom_scan_hashing`,
  `download_manifest_transfer`, and `pc_rom_operations` are direct sibling
  leaves, not alternate filesystem entry points.
- `ZAComboboxField.vue` remains the public form primitive. Its local state
  composable and input/suggestion fragments are private; the host owns Floating
  UI, root DOM, ARIA, attribute forwarding, focus restoration, delayed blur and
  document pointer lifecycle.
- `ZATable.vue` remains the public generic table primitive. Its local composable
  owns derived presentation state, sort emission and entry-animation lifecycle;
  it is intentionally absent from public barrels.

## Public facade and consumers

`backend/utils/archives.py` is the compatibility entry point for archive
classification, native readers, command-backed member enumeration and CHD
helpers. Its production consumers are:

- `backend/handler/filesystem/roms_handler.py`, including the mutable
  `ARCHIVE_READERS` seam.
- `backend/adapters/services/rahasher.py` for archive extraction and
  `ArchiveReadError` handling.
- `backend/endpoints/feeds.py` for compressed-file classification.

The facade imports used by those consumers are `ArchiveReadError`,
`detect_mime_type`, `is_compressed_file`, `read_basic_file`, `read_zip_file`,
`read_tar_file`, `read_gz_file`, `read_bz2_file`, `process_7z_file`, the
archive member readers, `extract_largest_archive_member`, `is_chd_file`, and
`extract_chd_hash`.

## Legacy patch bindings

Existing utility coverage patches names on `utils.archives`. They must remain
the execution source even after format-specific code moves:

| Facade binding | Affected behavior |
| --- | --- |
| `subprocess.run` | 7zz and bsdtar member inventory |
| `subprocess.Popen` | 7zz and bsdtar member streaming and extraction |
| `stream_extractor_until_idle` | idle timeout handling for member streams |
| `SEVEN_ZIP_TIMEOUT` | listing, no-output, and extraction deadlines |
| `log` | extraction and inventory failure diagnostics |

The private test-facing helpers include `_list_rar_file_members`,
`_bsdtar_member_pattern`, `_archive_member_command`, and all member-streaming
helpers reachable through the public readers. The facade must retain their
names and route them through injected facade bindings, rather than letting a
leaf module capture independent subprocess, logger, timeout, or streaming
objects.

## Relevant existing coverage

- `backend/tests/utils/test_archives.py` covers timeout, lazy ordered member
  streaming, RAR parsing, nested extraction, cleanup, and facade patches.
- `backend/tests/handler/filesystem/test_archive_crc_recovery.py` patches
  `roms_handler.ARCHIVE_READERS` and expects `ArchiveReadError` recovery.
- `backend/tests/adapters/services/test_rahasher.py` covers incomplete member
  inventory as optional RA evidence.
- `backend/tests/tasks/test_scan_operation_worker.py` maps `ArchiveReadError`
  to the scan warning outcome.

No baseline tests were run. The job's pre-UAT ban permits only the plan's
explicit scoped static check.

## Permitted static command results

| Command | Result | Notes |
| --- | --- | --- |
| `cd backend && trunk check utils/archives.py utils/archive_classification.py utils/archive_readers.py utils/archive_members.py utils/chd.py handler/filesystem/roms_handler.py handler/filesystem/rom_category.py handler/filesystem/rom_scan.py handler/filesystem/download_manifest_transfer.py handler/filesystem/pc_rom_operations.py` | Passed, `Checked 10 files`, `No issues` | Scoped backend check only. |
| `cd frontend && npm run typecheck` | Passed, exit code 0 | Re-run after `3f7baf951`; `vue-tsc --noEmit` emitted no diagnostics. |
| `cd frontend && npm run build` | Passed, exit code 0, built in 8.77 s | Re-run after `3f7baf951`; existing warnings included CSS `:deep` syntax diagnostics, large chunks, and direct `eval` in vendored `vue3-pdf-app`; they did not fail the build and are outside this refactor's files. |
| `wc -l` on all changed production modules | Passed, results below | Source-size inspection only. |

## Size record

The four original targets were 728, 1,302, 777, and 528 physical lines at
baseline commit `488a33b3e`. The final facade modules are 157, 475, 472, and
454 lines respectively. The focused leaves remain below the 500-line repository
limit.

| Module | Final lines |
| --- | ---: |
| `backend/utils/archives.py` | 157 |
| `backend/utils/archive_classification.py` | 38 |
| `backend/utils/archive_readers.py` | 155 |
| `backend/utils/archive_members.py` | 383 |
| `backend/utils/chd.py` | 48 |
| `backend/handler/filesystem/roms_handler.py` | 475 |
| `backend/handler/filesystem/rom_category.py` | 11 |
| `backend/handler/filesystem/rom_scan.py` | 198 |
| `backend/handler/filesystem/rom_scan_hashing.py` | 367 |
| `backend/handler/filesystem/download_manifest_transfer.py` | 273 |
| `backend/handler/filesystem/pc_rom_operations.py` | 176 |
| `frontend/src/v2/lib/forms/ZAComboboxField/ZAComboboxField.vue` | 472 |
| `frontend/src/v2/lib/forms/ZAComboboxField/useComboboxField.ts` | 111 |
| `frontend/src/v2/lib/forms/ZAComboboxField/ZAComboboxFieldInput.vue` | 157 |
| `frontend/src/v2/lib/forms/ZAComboboxField/ZAComboboxFieldSuggestions.vue` | 57 |
| `frontend/src/v2/lib/data/ZATable/ZATable.vue` | 454 |
| `frontend/src/v2/lib/data/ZATable/useZATable.ts` | 91 |

## Unrun verification and remaining risks

- No unit, integration, contract, regression, or Storybook test was run or
  created. Existing tests and stories remain the relevant behavioral seams.
- No browser, screenshot, gamepad, keyboard, theme, responsive, or live-service
  verification was run. Those comparisons are explicitly human-owned in
  `53-UAT.md`.
- Static gates validate types, buildability, scoped linting and line sizes only.
  They cannot prove preserved monkeypatch behavior, singleton identity,
  async/context cleanup, archive streaming, storage-policy enforcement, or
  visual and input parity.
