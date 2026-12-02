# Phase 56: Pre-UAT Technical Evidence

## Fresh isolated receipt — 2026-12-02

A fresh, session-based manual harness run completed against a disposable
synthetic PS3 fixture. It used no production game, NAS path, persistent stack
or browser. Cleanup removed the fixture root and Compose volumes.

- Fixture: 50 nested PS3 members, including `PS3_DISC.SFB` and
  `PS3_GAME/USRDIR`; total source bytes `4,378,853,376`, with a real member
  beyond 4 GiB.
- Standard attachment: `4,378,878,143` bytes. ZIP extraction preserved paths
  and sizes; source and extracted SHA-256 inventories matched. The reported
  equal source/extracted SHA-256 value was
  `ec013f0bac9cc45f5dbd1dd83b7902d74de1c837c4689577f79ebed57f458de0`.
- No complete ZIP artifact was retained in inspected application cache roots.
  Isolated disk growth was `8,779,268,096` bytes; this is temporary client
  attachment/extraction work, not a retained server archive.
- Full measured time from authorized manifest preparation through first byte
  was `1272.93 ms` for full delivery, `897.54 ms` for the over-4-GiB range,
  `818.92 ms` for matching If-Range, and `827.60 ms` for mismatching If-Range.
  These local-isolate measurements do not generalize to NAS latency.

## HTTP, integrity and resume observations

| Scenario | Fresh observation |
| --- | --- |
| Full attachment | `200` |
| Range | `206` |
| Matching strong If-Range | `206`, ETag matched |
| Mismatching If-Range | `200` |
| Bad If-Match | `412` |
| Invalid and unsatisfiable ranges | `416` |
| Range past 4 GiB | Requested `4296015872-4296016127`; traced verified raw block began at `4294967296`, length `4194304`; no prefix replay was observed. |
| Source mutation after start | `409`, lifecycle code `manifest_source_changed`, zero mixed bytes. |
| Expired manifest | `410` |
| Four concurrent ranges | all `206`; FD baseline and post-run were both `11`; peak RSS was `25688 KiB`. |

The receipt recorded empty inspected cache roots and successful cleanup. It is
the current verified-block technical receipt; earlier receipts are not used as
success evidence.

## Explicitly not established by this receipt

- Firefox, Chromium and handheld download-manager resume remain unrun human
  UAT. HTTP `206` is not browser-resume proof.
- No general NAS performance promise follows from local timing.
- This receipt does not establish service-restart behavior, changed rights,
  missing/truncated source, equal-size/reset-mtime mutation, or mutation
  during capture / between block verification and emission unless separately
  measured in a later isolated receipt.

Standard delivery remains a ZIP attachment requiring manual extraction. The
existing capability-detected folder downloader remains separate.
