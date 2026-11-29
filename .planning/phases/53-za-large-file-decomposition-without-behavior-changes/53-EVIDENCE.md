# Phase 53 Plan 01: Archive Compatibility Baseline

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
