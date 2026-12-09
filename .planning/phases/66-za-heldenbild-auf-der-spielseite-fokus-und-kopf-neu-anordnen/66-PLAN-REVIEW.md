# Phase 66 Plan Coverage Review

## Source coverage

| Source | Coverage |
|---|---|
| Goal: focal-aware Hero stage and reorganized Game Details head | 66-03 implements the measured renderer, 66-04 implements the shared desktop/mobile composition. |
| D-01 to D-05 | 66-03 implements intrinsic focal stage; 66-04 consolidates page art, contrast and navigation layers. |
| D-06 to D-09 | 66-03 centralizes 270px cover/stage projection; 66-04 supplies shared columns, moved controls and real seam repair. |
| D-10 | 66-01 owns nullable per-owned-Hero model fields, the concrete `0160_add_owned_media_focus.py` migration from current Hero head `0157_add_owned_media_hero`, a protected versioned API, and the generated client contract. The complete nullable pair is an explicit handler/schema invariant, not an unverified database-constraint assumption. |
| D-11 | 66-02 owns permission-gated click mapping, marker, immediate save and reset for every active owned Hero card, selected or retained. |
| D-12 to D-14 | Every plan specifies v2/token/decomposition limits; 66-05 documents and runs only permitted static evidence. |
| Deferred automatic detection, tests, and Stories | Explicitly excluded from all plans and recorded as post-UAT work in 66-05. |

## Dependency and ownership review

`66-01` is the sole foundation. It permits a version-current `ROMS_WRITE` caller to mutate any active same-ROM owned Hero by `media_id`; only the renderer resolves the selected Hero's stored focus. The exact migration path is `backend/alembic/versions/0160_add_owned_media_focus.py`, with a pre-commit source-graph check for a competing child of `0157_add_owned_media_hero` that excludes the planned `0160` file itself. The generated contract source is evidenced by `frontend/package.json` script `generate` and its existing local `http://127.0.0.1:3344/openapi.json` input: generation is permitted only when that already-running endpoint exposes the new contract, otherwise no generated file is guessed or hand-edited. `66-02` and `66-03` share no modified files and can execute in Wave 2. `66-04` consumes both their interfaces and therefore follows in Wave 3. `66-05` documents and verifies the final composition in Wave 4. The plan count is five, below the eight-plan cap.

## Pre-UAT guard review

No task creates or changes a test or Storybook story, starts a browser or Docker resource, touches data/media/environment files, invokes a provider, or schedules a full test suite. Plan 66-05 contains the only permitted static commands: token generation, typecheck, locale parity/sort, targeted Trunk check, and production build.
