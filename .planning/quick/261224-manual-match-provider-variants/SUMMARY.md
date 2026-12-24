---
title: Bounded provider variants for manual console matching
status: complete
---

# Bounded provider variants for manual console matching

## Outcome

The existing console match endpoint now asks every provider once with the
operator title and retries only empty, enabled providers through a bounded,
sequential variant list. That list keeps numbers and edition/platform tokens,
supports article order, punctuation, a characteristic suffix, and confirmed
canonical or alternative ROM names. A fallback result must exactly match the
variant or end in it, so suffixed DX, Redux, and Remake alternatives remain
separate for manual review.

Provider-native IDs are deduplicated only within their own provider. A bounded
provider-failure header lets the existing dialog retain usable results and show
an explicit warning instead of presenting a partial failure as no result. The
cover and confirmation paths, SteamGridDB's cover-only role, original filename,
learning input, and all persisted ROM links remain untouched.

## Verification

- Python syntax compilation passed for the endpoint and variant helper.
- `npm run typecheck` passed.
- Focused `trunk check` and `git diff --check` passed.
- No tests, browser/UAT harness, live provider request, database, NAS, Docker,
  Portainer, deployment, merge, push, or release action ran.
