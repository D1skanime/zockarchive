---
quick_id: 261226-regional-learning-marker
status: complete
job_id: 261224-3ae8
---

# Regional local-marker learning repair

## Outcome

The learned grammar now separates a repeatedly confirmed terminal local marker
from the regional token directly before it. The marker remains data-derived: it
requires two independent observations from distinct source and selected game
identities. No marker, region, or title spelling is hard-coded.

The complete source context remains stored and used for identity checks. Only a
lookup variant removes the pair of a recognized region plus supported terminal
marker. Editions, language tags, serials, sequel values, exact links, hashes,
and provider validation remain separate and unchanged. A nested scan supplies
the game folder name as its learning context; the contained ROM remains the
hash input.

## Verification

- Focused Python compilation, Trunk check, and whitespace validation passed.
- A read-only invocation against the running Dev resolver and active GB evidence
  returned `open` decisions with learned LaunchBox and ScreenScraper variants
  for all four real unimported folder contexts: Adventures of Lolo (Europe),
  Aladdin (Europe), A-mazing Tater (USA), and Alleyway (World), each ending in
  the data-derived local marker.
- The transformed lookup titles were respectively `adventures of lolo`,
  `aladdin`, `a mazing tater`, and `alleyway`. IGDB retained its original query
  because no active evidence supports an IGDB transformation.
- No scan, provider request, database write, NAS write, media change, test, or
  test suite ran. The read-only process emitted two pre-existing SQLAlchemy
  relationship warnings unrelated to learning.

## Root UAT preparation

1. Use at most two real unimported GB directories, preferably Adventures of
   Lolo (Europe) and Alleyway (World), and keep the NAS read-only.
2. Run a targeted QUICK scan. Confirm the scan context is the selected game
   directory, the original request remains first, and the bounded LaunchBox and
   ScreenScraper regional-marker variants follow. Record provider requests,
   results, and any open outcome without treating a candidate as a confirmation.
3. Confirm exact/hash paths and existing 52 German GB assignments remain
   unaffected. Keep the accepted Community export, reimport, withdrawal,
   rollback, and personal-priority evidence without repeating it.
4. Root performs the desktop and mobile browser pass. No browser automation was
   run under the project-specific browser policy.

## Documentation

`docs/BACKEND_ARCHITECTURE.md` now describes the regional-marker grammar and
the nested-folder versus direct-file source-context boundary.
