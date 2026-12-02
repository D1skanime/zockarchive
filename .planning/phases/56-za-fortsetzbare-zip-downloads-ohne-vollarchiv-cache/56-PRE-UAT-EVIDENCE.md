# Phase 56: Pre-UAT Technical Evidence

## Scope and isolation

Manual measurement on 2026-12-02 with `backend/tools/measure_deterministic_zip64_delivery.py` only. The tool created a fresh `$TMPDIR` fixture root, root-local `external_read_only` storage, one relative `PS3` mapping, synthetic Platform/ROM, verified `folder-download` component and 50 inventory members. It obtained the opaque manifest only through the authorized `POST /api/roms/{rom_id}/download-manifests` route. No browser, NAS, production service, repository Compose project, or persistent stack was used.

The fixture contained `PS3_DISC.SFB`, `PS3_GAME/USRDIR`, nested small non-zero files and one deterministic repeating-`1..255` member. The physical storage root was `0555` during the API measurement.

## Successful receipt

| Observation | Actual value |
| --- | --- |
| Large source member | 4,296,015,872 bytes, non-zero verified |
| Source SHA-256 | `ecc3711899ef11507da4ef5efe4bb97d7b40ac644d7d00e9161fcb5f68b754ff` |
| Extracted SHA-256 | `ecc3711899ef11507da4ef5efe4bb97d7b40ac644d7d00e9161fcb5f68b754ff` |
| Source/extraction inventory | 50 members; exact path, byte-count and SHA-256 comparison passed |
| Attachment bytes | 4,296,040,639 |
| Client temporary disk growth | 8,592,392,192 bytes |
| Client temporary attachment/extraction | removed after comparison |
| Server archive cache | no archive output path configured; no durable server archive retained |
| Cleanup | root and Compose volumes removed |

The fixture ZIP64 extraction passed only after correcting the deterministic stream so central-directory records are emitted at their calculated offsets, after all local data records.

## Protocol matrix

| Request | Expected | Actual | TTFB (ms) |
| --- | ---: | ---: | ---: |
| Full attachment | 200 | 200 | 800.90 |
| Range beyond 4 GiB | 206 | 206 | 827.49 |
| Matching `If-Range` | 206 | 206 | 837.32 |
| Non-matching `If-Range` | 200 | 200 | 771.63 |
| Non-matching `If-Match` | 412 | 412 | 760.94 |
| Multiple range | 416 | 416 | 755.74 |
| Unsatisfiable range | 416 | 416 | 867.10 |

The completed attachment first-byte observation was 721.09 ms. The range case starts at byte 4,294,967,296; the server's interval composer therefore uses only the intersecting source interval and does not construct a server-side full archive or replay a prefix. The receipt confirms the isolated client copy is temporary and removed, which is distinct from server-side cache behavior.

## Disposable migration evidence

MariaDB and PostgreSQL both passed `fresh-0150-upgrade-downgrade-1-and-heads-upgrade`. The targeted fresh `0150_persist_download_manifest_zip_layout` upgrade/downgrade avoids globally downgrading the unrelated `0144_rom_scan_version_transitions` Alembic head; `upgrade heads` was recorded separately afterward.

## Limits and browser UAT

Not measured in this non-browser run: Firefox/Chromium behavior, controlled aborted stream, source-change/expiry lifecycle mutation, concurrency, process RSS, descriptor counts and detailed source-interval trace. They remain live-UAT or follow-up technical observations; this record makes no browser-success claim.
