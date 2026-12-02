---
phase: 56
status: gaps_found
verified: 2026-12-02
scope: immutable-generation capability unavailable, with browser acceptance pending
re_verification: 4dde73e57
gaps:
  - truth: "Interrupted standard ZIP attachments can safely resume through the deterministic range-addressable ZIP/ZIP64 representation."
    status: failed
    reason: "The current mapped filesystem deliberately has no storage-issued immutable generation that it can reopen for a later Range request. The implementation therefore falls back to the legacy forward-only attachment and returns 416 for a Range request. This is safe but does not deliver the phase's resumable-attachment outcome."
    artifacts:
      - path: "backend/handler/filesystem/roms_handler.py"
        issue: "immutable_download_generation() returns None for every regular mapped filesystem."
      - path: "backend/handler/database/download_manifests_handler.py"
        issue: "Missing immutable-generation evidence leaves the archive layout and ETag uncreated."
      - path: "backend/tools/measure_deterministic_zip64_delivery.py"
        issue: "The post-change isolated run did not reach protocol execution, so it produced no controlled-unavailable, early-EOF, or resume receipt."
    missing:
      - "A mapping storage capability that captures an opaque immutable generation and reopens that exact generation after service restart."
      - "A fresh successful isolated receipt against that capability, including range resume, source-generation mismatch, early EOF, resource cleanup, and no app-side archive retention."
---

# Phase 56 Verification

## Evidence matrix

| Evidence area | Result | Authority | Notes |
| --- | --- | --- | --- |
| Static health | recorded | `56-05-SUMMARY.md` | Scoped checks, frontend typecheck, production build, and diff checks were recorded before this plan. They are not browser proof. |
| Isolated ZIP64 protocol | failed, fail-closed | `backend/handler/filesystem/roms_handler.py`, `backend/handler/database/download_manifests_handler.py`, `backend/handler/download_manifest_delivery.py` | The regular mapped filesystem returns no immutable-generation handle. Archive layout/ETag creation is skipped, and the legacy forward-only route rejects `Range` with `416`. This prevents unsafe resumed bytes, but does not provide the resumable standard attachment required by the phase goal. |
| D-11 lifecycle and resource receipt | incomplete | `56-PRE-UAT-EVIDENCE.md`, `261202-l7r` summary | Historical D-11 observations are not acceptance evidence after the immutable-generation review. The post-change isolated harness stopped while disposable services were becoming ready, before protocol execution; no new controlled-unavailable, early-EOF, source-generation, or cleanup-success receipt exists. |
| Server archive-cache boundary | limited direct-app scope | `56-PRE-UAT-EVIDENCE.md`, `backend/tools/measure_deterministic_zip64_delivery.py` | The direct harness can inspect application-owned locations only. It starts no proxy, therefore proxy buffering/cache behavior is unmeasured. |
| Firefox standard attachment resume and extraction | pending external end-of-phase UAT | `56-UAT.md` and its future central record | No Firefox browser result exists. Protocol evidence is not a substitute. |
| Chromium standard attachment resume and extraction | pending external end-of-phase UAT | `56-UAT.md` and its future central record | No Chromium browser result exists. Firefox evidence cannot substitute. |
| Enhanced File System Access direct-folder smoke | pending external end-of-phase UAT | `56-UAT.md` and its future central record | A separate preservation smoke check only. It does not prove attachment resume. |
| Unsupported-browser ZIP attachment fallback | pending external end-of-phase UAT | `56-UAT.md` and its future central record | Must remain attachment plus user-managed extraction, not automatic folder output. |

## Verification conclusion

The implementation now prevents a false immutable-manifest claim: deterministic
ZIP resume is unavailable unless storage can reopen the captured opaque
generation. This is a correct fail-closed safety behavior, but it means the
phase goal of a resumable standard ZIP attachment is not achieved on the
currently supported mapped filesystem. The post-change harness did not reach
the protocol stage, so no current receipt proves the controlled unavailable,
early-EOF, or source-generation lifecycle.

Browser rows remain pending until the central end-of-phase live UAT runs the browser-specific protocol in `56-UAT.md` against the isolated synthetic fixture and records its own results. That central record is the only authority allowed to change a pending browser row.

## Re-verification after `165b668e8`

Static tracing confirms the intentional capability boundary: `FSRomsHandler`
returns no immutable generation for a regular mapped filesystem, manifest
creation consequently does not persist a deterministic archive representation,
and attachment delivery remains on the legacy no-range path. The migration and
model fields prepare a binding, but they do not supply a storage backend capable
of capture-and-reopen.

The prior D-11 receipt is retained only as historical context. The new isolated
harness attempt failed before its protocol stage, so its summary cannot be used
as evidence of a successful fail-closed observation or cleanup receipt. Proxy
behavior was not exercised.

The blocking prerequisite is a mapping storage capability that captures an
opaque immutable generation and can reopen that same generation after a service
restart. Once available, it needs fresh isolated range-resume, source-generation
mismatch, early-EOF, resource-cleanup, and app-cache evidence. Browser
acceptance also remains pending and cannot close this technical gap.

## Boundaries retained

- Standard delivery remains one ZIP or ZIP64 attachment followed by client-side extraction.
- The existing capability-detected enhanced downloader remains the only direct-folder path.
- The inclusive known-total-size eligibility rule remains unchanged.
- No browser automation, production access, NAS access, or test suite was run or added by this evidence publication.
- A browser download manager declining resume is a result to report, not a behavior to simulate or reinterpret as success.
