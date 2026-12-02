---
phase: 56
status: human_needed
verified: 2026-12-02
scope: isolated D-11 technical evidence complete, with browser acceptance pending
re_verification: 4dde73e57
---

# Phase 56 Verification

## Evidence matrix

| Evidence area | Result | Authority | Notes |
| --- | --- | --- | --- |
| Static health | recorded | `56-05-SUMMARY.md` | Scoped checks, frontend typecheck, production build, and diff checks were recorded before this plan. They are not browser proof. |
| Isolated ZIP64 protocol | recorded | `56-PRE-UAT-EVIDENCE.md` | The synthetic fixture recorded deterministic extraction plus `200`, `206`, `412`, and `416` behavior. A range beyond 4 GiB and matching/non-matching `If-Range` were observed. |
| D-11 lifecycle and resource receipt | verified | `56-PRE-UAT-EVIDENCE.md`, `backend/tools/deterministic_zip64_d11_observations.py` | Static re-verification of `4dde73e57`: the post-mutation request carries both `Range: bytes=4294967296-4294967551` and the pre-mutation ETag as `If-Range`, and requires `409 manifest_source_changed`. Four streams are held at a barrier while four RSS samples are taken, so the published `28940` KiB value is an active-window sampled maximum, not a post-completion snapshot. The prior exact source-read, descriptor-cleanup, expiry, and cleanup receipt claims remain represented. |
| Server archive-cache boundary | verified within isolated-app scope | `56-PRE-UAT-EVIDENCE.md`, `backend/tools/measure_deterministic_zip64_delivery.py`, `docker/nginx/templates/default.conf.template` | The directly started isolated app uses root-local `ROMM_BASE_PATH` and `RESOURCES_BASE_PATH`; its ZIP-cache and upload-temp inventories are measured before and after traffic and must remain empty. The harness does not start Nginx, so its root-local proxy directories are not runtime proxy measurements. The proxy boundary is static: the deployed `/api` template disables `proxy_request_buffering` and `proxy_buffering`. No browser or deployed-proxy runtime claim is made. |
| Firefox standard attachment resume and extraction | pending external end-of-phase UAT | `56-UAT.md` and its future central record | No Firefox browser result exists. Protocol evidence is not a substitute. |
| Chromium standard attachment resume and extraction | pending external end-of-phase UAT | `56-UAT.md` and its future central record | No Chromium browser result exists. Firefox evidence cannot substitute. |
| Enhanced File System Access direct-folder smoke | pending external end-of-phase UAT | `56-UAT.md` and its future central record | A separate preservation smoke check only. It does not prove attachment resume. |
| Unsupported-browser ZIP attachment fallback | pending external end-of-phase UAT | `56-UAT.md` and its future central record | Must remain attachment plus user-managed extraction, not automatic folder output. |

## Verification conclusion

The static and isolated synthetic records support the immutable manifest, deterministic ZIP64 representation, conditional HTTP boundary, no-full-archive-cache design, and the complete D-11 technical receipt. The receipt does not prove navigated attachment interruption or resume in Firefox or Chromium.

Browser rows remain pending until the central end-of-phase live UAT runs the browser-specific protocol in `56-UAT.md` against the isolated synthetic fixture and records its own results. That central record is the only authority allowed to change a pending browser row.

## Re-verification after `4dde73e57`

The three previously overclaimed D-11 statements were checked against the changed
harness, not its summary. The changed-source operation is now a real conditional
range resume, and RSS is sampled while the four coordinated streams remain open.
The cache statement is narrowed to what the isolated run can establish: app
locations are measured directly, while the proxy non-buffering contract is read
from the deployment template because no proxy is started by this harness.

The technical receipt is therefore sufficient for the isolated-app claims. The
phase remains `human_needed`, rather than passed, because Firefox, Chromium,
File System Access, and unsupported-browser acceptance still require the live
browser protocol.

## Boundaries retained

- Standard delivery remains one ZIP or ZIP64 attachment followed by client-side extraction.
- The existing capability-detected enhanced downloader remains the only direct-folder path.
- The inclusive known-total-size eligibility rule remains unchanged.
- No browser automation, production access, NAS access, or test suite was run or added by this evidence publication.
- A browser download manager declining resume is a result to report, not a behavior to simulate or reinterpret as success.
