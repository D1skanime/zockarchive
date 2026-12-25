---
quick_id: 261225-learning-transfer-uat
status: complete
job_id: 261224-3ae8
---

# Learning-transfer UAT repair

## Outcome

The community evidence merger now orders generation tokens with an explicit,
nullable-generation-safe key. The lifecycle marker stays in the cache token,
so activation, rollback, retraction, and projection changes still invalidate a
decision without a `None`/integer comparison failure.

Provider-specific query variants now learn a bounded trailing local-label
grammar from at least two independent, distinct confirmed source names. The
variant applies the grammar to a new source name instead of returning a known
provider title. Edition, language, and serial suffixes remain ineligible; the
original source context, deterministic transliteration, hash and exact-link
paths remain separate.

Candidate-cap decisions remain open, but retain the bounded lookup variants so
a common local naming suffix cannot suppress the search-transfer path.

## Verification

- Focused Python compile, Trunk format/check, and whitespace validation passed.
- A direct, read-only invocation in the existing Dev application completed with
  active personal evidence, active generations, and a lifecycle marker.
- The confirmed V-rally source remained provider-qualified `exact` for
  LaunchBox `19924`.
- Previously unconfirmed `Tetris (Germany)-d1sk` and
  `Kirbys Dream Land (Germany)-d1sk` remained `open` due the bounded candidate
  cap, while each exposed learned LaunchBox and ScreenScraper lookup variants
  without the corroborated suffix. No provider request, scan, mutation, or
  artificial fixture was created.
- No tests or test suites were added or started. No browser automation or
  inspection ran; Root retains browser UAT under the project browser policy.

## Documentation

`docs/BACKEND_ARCHITECTURE.md` now describes the suffix grammar, protected
signals, and nullable lifecycle-token ordering.
