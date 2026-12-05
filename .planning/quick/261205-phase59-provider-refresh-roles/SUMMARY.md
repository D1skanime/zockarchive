# Provider refresh and role projection, summary

## Outcome

The media-only refresh now queries every selected eligible provider even when
that provider already has a retained inventory. A returned payload replaces an
origin only when its provider ID confirms the selected ROM. Transport failures,
disabled handlers, denied access, and unconfirmed payloads leave the prior
origin-local inventory intact.

The regular scan path now persists confirmed ScreenScraper, LaunchBox, and
Libretro images through the existing origin-qualified owned-media publisher.
ScreenScraper fanart and wheel images become artwork and logo candidates;
LaunchBox maps only game Fanart Background and Clear Logo images; Libretro keeps
Named Snaps, Titles, and Logos separate, publishing no logo as a screenshot or
background. No new crawler, upload store, API route, or UI was added.

## Provider evidence ledger

| Provider group | Evidence classification |
| --- | --- |
| IGDB, Steam, SteamGridDB | Root observed isolated normal Dev refreshes with retained/cache inventory. This does not prove a fresh upstream response. |
| ScreenScraper | Code supports box cover, screenshot, fanart artwork, and wheel logo. The infrastructure heartbeat and authenticated account/media request are distinct; the recorded account 403 remains blocked. |
| LaunchBox | Code projects existing game-level Fanart Background and Clear Logo response fields. Existing bulk/index or local adapter only, no public page crawl was performed. |
| Libretro and ES-DE gamelist | Code/local-parser evidence only. Libretro title screens are not owned screenshot/artwork candidates. |
| Other configured providers | No artwork or title-logo role was inferred. Disabled, keyless, identity-only, platform-logo-only, and proxy-backed paths remain unsupported or blocked as applicable. |

## Verification

- `trunk fmt` on the changed backend and architecture files completed.
- `trunk check --no-fix` on those files passed with no issues.
- `git diff --check` passed.
- No tests or complete suites ran, per the pre-UAT policy.
- No external provider request, credential change, production action, or agent
  browser action occurred.

## Root UAT handoff

Root should run the normal Dev media refresh with one provider selected at a
time, then record whether the result was a fresh response, retained/cache,
code-only, disabled, or blocked. Verify that an extra returned item is added
through the existing owned-media list, a provider failure preserves retained
items and active user choices, and a suppressed provider logo remains
suppressed. Repeat the relevant detail checks on desktop and mobile.
