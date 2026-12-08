# Phase 63 scoped closeout

This is a scoped evidence matrix for human release review. It is not a full
product or security audit and does not grant version 1.0 approval. Every row
links to observed evidence or an explicit limit; no row authorizes a release.

| Class | Scope item | Evidence or limit | Release-review interpretation |
| --- | --- | --- | --- |
| Confirmed evidence | Beta25 full exact tag, digest, amd64 pull, isolated owned-resource cleanup | [full receipt](63-BETA25-FULL-RECEIPT.json), [lifecycle evidence](63-BETA25-LIFECYCLE-EVIDENCE.md) | Observed only for `0.1.0-beta.25`; it is not an application lifecycle result. |
| Confirmed evidence | Beta25 slim exact tag, digest, amd64 pull, isolated owned-resource cleanup | [slim receipt](63-BETA25-SLIM-RECEIPT.json), [lifecycle evidence](63-BETA25-LIFECYCLE-EVIDENCE.md) | Observed only for `0.1.0-beta.25-slim`; it is not an application lifecycle result. |
| Confirmed fix and static contract | One PDF viewer pipeline and distinct local-download/server-refresh wording | [manual assessment](63-MANUAL-LOCAL-ASSESSMENT.md), [frontend architecture](../../../docs/FRONTEND_ARCHITECTURE.md) | Existing server eligibility remains `canEdit && !!rom.url_manual`; unlink cannot revive a stale source. |
| Confirmed historical evidence | Historical full-gate reconciliation | [skip assessment](63-SKIP-ASSESSMENT.md) | The raw frontend log records 1,894 passing assertions. This is historical evidence, not a new regression run. |
| Genuine review blocker | Full and slim exact-image lifecycle | [lifecycle evidence](63-BETA25-LIFECYCLE-EVIDENCE.md), receipts | Both generated app containers refused the local setup/library HTTP probes; neither predecessor was locally observable. No setup, login, library, download, upgrade, backup, restore, restart/login, or preservation comparison is claimed. |
| Missing evidence | arm64 application runtime smoke | [lifecycle evidence](63-BETA25-LIFECYCLE-EVIDENCE.md) | Workflow configuration lists arm64, but this x86_64 host had no arm64 runtime capacity. |
| Missing evidence | PDF lifecycle and input runtime behavior | [manual assessment](63-MANUAL-LOCAL-ASSESSMENT.md) | The authorized single local proof was attempted but Docker Buildx could not create its activity file in a read-only host directory before browser startup. Redacted evidence is retained at `/tmp/za-261207-6d07-pdf-browser-evidence`; first/middle-page paint, navigation/zoom bounds, tab/modal return, remount/reload, delayed loading, desktop/mobile behavior, simulated routing, and real-controller operation remain human UAT. The later limited manual-scroll observation is recorded separately below. |
| Confirmed human UAT, limited scope | Manual scroll and Hero/mobile/background flows | Human and Root task notes dated 2026-12-08 | Manual scrolling and the Hero/mobile/background flows were later observed separately, including actual intermediate background-fade opacity. These observations do not establish physical controller operation, the full manual checklist, lifecycle recovery, or a version 1.0 release decision. |
| Accepted limit | Embedded ScreenScraper developer credentials | [release operations](../../../docs/RELEASE.md#credential-boundary) | Their existence is accepted without exposing, rotating, validating, or expanding credential scope. It is not a release blocker. |
| Accepted limit | Seven historic deletion skips | [skip assessment](63-SKIP-ASSESSMENT.md) | They remain superseded by the bounded external-denial matrix. Their obsolete read-only success expectations must not be re-enabled. |
| Genuine review blocker | GameCube RVZ fixture gap | [skip assessment](63-SKIP-ASSESSMENT.md) | No lawful small-fixture result exists yet. This residual interoperability gap needs human release-risk disposition. |
| Genuine review blocker | Wii RVZ fixture gap | [skip assessment](63-SKIP-ASSESSMENT.md) | Independent of the GameCube gap, with no replacement coverage claimed. |
| Genuine review blocker | CHD permission-denial gap | [skip assessment](63-SKIP-ASSESSMENT.md) | Independent of both RVZ gaps. A non-root isolated result is not available. |

## Required review sequence

An independent plan review preceded product modifications. A later independent
change review and technical static verification follow the modifications. Human
browser UAT then reviews the runtime-only items in [63-UAT.md](63-UAT.md).
The human release owner alone decides whether evidence limits and genuine
blockers are acceptable, and whether any separately authorized release action
may occur.
