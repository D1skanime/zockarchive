---
quick_id: 261225-quick-scan-learning-variants
status: complete
job_id: 261224-3ae8
---

# QUICK scan learning-variant repair

## Outcome

Newly discovered, still-open QUICK scans now consume the existing bounded
provider query variants for IGDB, MobyGames, ScreenScraper, and LaunchBox.
Existing assignments, complete/update scans, and media handling retain their
previous paths. UNMATCHED behaviour is unchanged.

A shared terminal local label can support a lookup transformation only after
independent evidence from at least two distinct source names and selected game
identities. It cannot by itself create a ranked game-identity suggestion: a
candidate now also needs a source anchor present in its selected title. Region,
edition, language, serial, sequel, exact-link, hash, transliteration, and
provider validation boundaries remain intact.

## Verification

- Focused Python compilation, Trunk check, and whitespace validation passed.
- A read-only invocation in the running Dev application verified that only a
  newly added, open QUICK decision enables variants, while an existing QUICK
  item and a missing decision do not.
- The same invocation verified that the shared `Germany`/`d1sk` filename style
  cannot make Tetris a V-rally identity candidate, while a title-backed V-rally
  context remains eligible for normal candidate evaluation.
- No scan, provider request, database mutation, media action, test, or test
  suite ran. No browser automation or inspection ran under the project browser
  policy.

## Root UAT preparation

1. Select real, still-unidentified GB files with the active learned local suffix
   and no exact/hash identity. Record the original filename, current metadata
   state, and provider log lines before the scan. Do not rename or alter NAS
   files.
2. Start a ROM-targeted QUICK scan for each selected item. Compare its ordinary
   original-name request with the bounded transformed request in the same scan,
   then record the provider, query order, returned candidate, applied result or
   open outcome, and request count. This is the reversible baseline-versus-
   learned comparison; no existing assignment is deleted.
3. Use the existing private withdrawal UI only for the supporting community
   evidence. After activating its delta, repeat a selected still-open QUICK
   scan and confirm the transformed request is absent while personal exact
   links remain. Re-activate the prior generation to restore the package and
   repeat only that open check.
4. Keep confirmed Community export, reimport, withdrawal, rollback, and
   personal-priority results as accepted evidence unless this focused path
   changes them. Root performs the desktop and mobile browser pass.

## Documentation

`docs/BACKEND_ARCHITECTURE.md` now records the QUICK eligibility boundary and
the distinction between local naming grammar and title identity.
