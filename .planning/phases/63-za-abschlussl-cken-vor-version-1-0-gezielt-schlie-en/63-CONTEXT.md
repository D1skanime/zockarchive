# Phase 63: ZA Abschlusslücken vor Version 1.0 gezielt schließen - Context

**Gathered:** 2026-12-07
**Status:** Ready for planning
**Mode:** Autonomous, requirements supplied by the release owner

## Job Binding

This GSD context belongs to ki-run job `261207-6d07`. The tracked mapping
`.planning/ki-run/261207-6d07.json` binds `job_id` `261207-6d07` to
`phase_dir` `.planning/phases/63-za-abschlussl-cken-vor-version-1-0-gezielt-schlie-en`,
which is this Phase 63 directory.

<domain>
## Phase Boundary

Produce an evidenced release candidate for human review, not a release. The phase
verifies the already built Beta25 full and slim images in isolated, disposable
resources, assesses the existing v2 manual path statically and clarifies its
action labels, reserves browser-visible viewer lifecycle behavior for human UAT,
evaluates the ten historical test skips,
and brings release operations documentation and closeout evidence up to date.
It does not publish, merge, push, mutate production resources, contact metadata
providers during routine verification, rotate credentials, or claim version 1.0
is released.
</domain>

<decisions>
## Implementation Decisions

### Release evidence
- Start from exact `ghcr.io/d1skanime/zockarchive:0.1.0-beta.25` and
  `:0.1.0-beta.25-slim`; distinguish available multiarch build evidence from
  runtime smoke evidence and disclose absent arm64 runtime capacity.
- Use the existing isolated harness and only disposable job-owned data,
  networks, containers, and volumes. The source archive is read-only.
- Name the upgrade source version and fixture exactly. Prove installation,
  setup/login, library and a small download, then upgrade, backup, restore,
  restart/login, and preservation of catalog, media, identifiers, settings,
  and selections.
- A backup is a data rollback point, not a code rollback claim. Never use a
  Beta25 result as evidence for a subsequently changed candidate.

### Historical regression evidence
- Inspect `gate-15-full` and job `261207-60f7` evidence before rerunning
  anything. Report the corrected frontend total as 1,894 assertions, while
  retaining the historical unique-name explanation.
- For every remaining named skip, record its real reason, replacement coverage,
  and release relevance. The seven old deletion tests must remain superseded by
  their bounded external-denial matrix, not be re-enabled with obsolete
  read-only success expectations.
- Do not procure games or generate large fixtures for GameCube/Wii RVZ. Assess
  small lawful alternatives and state any residual fixture gap. Assess the CHD
  permission skip independently from the RVZ skips.
- Add no tests before human live approval. Do not weaken, hide, or add skips.

### Manual viewer and actions
- Before UAT, inspect the current `PdfViewer`/`vue3-pdf-app` path statically
  and record the missing browser-visible lifecycle evidence. First/middle-page,
  navigation/zoom, modal/tab/remount/reload, delayed-load, and desktop/mobile
  checks belong exclusively to the human UAT guide. Keep a single viewer pipeline.
- Preserve user files and existing mutation, permission, error, and unlink
  behavior. In particular, provider unlink must not reactivate a stale manual
  source; do not restore ScreenScraper ID 291010 or make a Diablo IV source
  claim.
- Make the local-PDF download and server-side source refresh visibly and
  accessibly distinct, with localized wording. The download arrow remains a
  local download; the cloud action remains a server-side source re-fetch.
- The affected v2 section must reuse existing primitives and leave unrelated
  appearance unchanged. Stories and new tests wait for live approval.

### Documentation and closeout
- Update `docs/RELEASE.md` for actual Beta25 full/slim tags, architectures,
  setup, update, backup/restore, exact-tag policy, evidence, and known limits.
- Document the accepted embedded ScreenScraper developer credentials factually,
  without exposing or changing them. Never represent it as a release block.
- Produce a scoped closeout matrix: confirmed fixes and evidence, missing
  evidence, accepted limits, and genuine release blockers. It is not a full
  security or product audit and must not grant version 1.0 approval.
- Include an independent plan review before product modifications, independent
  change review afterwards, technical verification, and a concise human UAT
  checklist. Release approval remains with the human.

### the agent's Discretion
- Record the viewer lifecycle evidence limitation and reserve any lifecycle/layout
  repair for a separately authorized post-UAT change.
- Select harmless local fixture contents and isolated harness naming.
- Divide implementation into at most eight dependency-aware plans.
</decisions>

<code_context>
## Existing Code Insights

### Reusable Assets
- `frontend/src/v2/components/GameDetails/PdfViewer.vue` embeds the established
  `vue3-pdf-app` viewer and exposes its toolbar through `id-config`.
- `ManualSubtab.vue` already owns primary-manual selection, mutations,
  permission checks, source-refresh state, and remount keys.
- The Phase 62 manual assessment identifies the blank 300x150 canvas as a
  layout/remount timing candidate, not PDF corruption.
- Existing isolated verification tooling and prior job evidence are available
  under the allowed ki-run job data path.

### Established Patterns
- v2 composes `@v2/lib` primitives, uses localized labels, and keeps backend
  mutation authority in the existing ROM API layer.
- Manual source refresh is conditional on `url_manual`; it must remain absent
  after provider-source revocation.
- Documentation and GSD evidence are committed alongside implementation.

### Integration Points
- The manual view is mounted from `ManualSubtab.vue` in Game Details Media.
- Release instructions live in `docs/RELEASE.md`; build/publish workflow and
  exact image tags provide the operational contract.
- Upgrade/backup/restore evidence belongs to the isolated existing harness and
  job-owned temporary resources only.
</code_context>

<specifics>
## Specific Ideas

- The prior Diablo manual observation used a valid, parseable PDF that appeared
  correctly after reloading, so diagnose initialization rather than replacing
  the stored manual.
- The working-tree base is `32c61f0cca4cfb511ce5c4b76866c7352c34ea7c`.
- No browser automation or human checkpoint is part of this job. Human browser
  review happens after it, using the generated UAT notes.
</specifics>

<deferred>
## Deferred Ideas

- New automated tests and Storybook stories for the approved behavior.
- Any credential-injection redesign, credential rotation, or ScreenScraper ID
  correction requiring provider lookup.
- arm64 runtime smoke where no suitable runtime is available.
</deferred>
