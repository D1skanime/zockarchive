---
phase: 92
plan: 03
subsystem: community-workspace
provides:
  - Protected community overview, catalog, exact-locale coverage and editorial lists.
  - Revision-checked individual contribution and identity-candidate review.
affects: [92-04, 92-05, 92-06, 92-07, 92-08]
---

# Community catalog and editorial lists

The v2 settings navigation opens Community Management behind the existing
scope and deployment-owner gates. An overview, catalog, translation coverage,
contribution and conflict views consume protected server data. Namespace,
filters, sort, page cursor and review layout are represented in the URL. Catalog
details page identifiers and descriptions against a checked generation. The
coverage matrix renders all 18 exact variants, including zero counts, and opens
the matching missing-description filter. Lists expose unavailable, empty,
loading and error states; known changed revisions or cursors have a distinct
message. Operators with write scope can queue incomplete projections.

Contribution details show the recorded source, rights, comparison, revision
and paginated decision history. Existing individual review and identity-candidate
assessments require confirmation and retain the server's revision checks.
Identifier contributions remain non-approvable until the later individual
reference workflow exists. The compact and split arrangements use existing v2
primitives and collapse to one column on narrow layouts. Evidence and package
tabs remain disabled because their later workflows are not implemented.

Generated API types were obtained from the application OpenAPI schema. Scoped
Trunk checks, frontend typecheck and production build passed. Locale key parity
and ordering checks passed across all 18 locales. The human will review the
layout, accessible interaction and actual data on desktop and mobile in Dev
UAT; no browser, new test, Storybook, provider or deployment was used here.
These checks do not verify batch selection, consequences, community-evidence
administration or publishing, which remain subsequent phase work.

Later plans added the individual identifier review, evidence and package views;
the disabled-tab statement above describes the original Plan 03 handoff only.
