---
phase: quick
plan: 261229-kqt
status: complete
completed: 2026-12-29
---

# Intelligence review UAT correction

The queue now presents compact case rows, locally served platform icons, labelled filenames and filename-derived region hints, visible date boundaries, current open counts and active filters. Detail leads with the current review status, a local-learning explanation, recognized information, the existing manual match action and saved provider observations. Technical decision data and history remain available in disclosures. No provider media is fetched by review views. German and English strings are included.

Current status and status filters derive directly from active manual confirmations and retractions; successful manual matches refresh the review view. Historical decisions remain intact. A small disposable SQLite probe confirmed that a stale projected `open` case with an active confirmation immediately appears `confirmed` and no longer matches the open filter. The provider details return bounded observations from the same saved scan operation, not an inferred query.

Read-only inspection of the supplied Dev cases found the later QUICK observations selected LaunchBox but did not invoke it; earlier recorded observations reported `no_match`. Actual search strings were not saved. The ordinary filename parser retains `(Germany)-d1sk` in these examples, which is a hypothesis rather than proof of the earlier miss. The current matching-name sample contains three games, one confirmed game and one confirmed context, insufficient for a suffix rule. The later Active Learning stage records independent-game, confirmation and counterexample criteria.

Scoped Trunk, typecheck, build, Python compilation, localization check and the targeted status probe passed. No test suite or scan ran. Browser inspection remains the human/Root Dev UAT under the project-specific `visual_check=false` decision; the desktop/mobile handoff is updated. The small probe does not establish production query performance.
