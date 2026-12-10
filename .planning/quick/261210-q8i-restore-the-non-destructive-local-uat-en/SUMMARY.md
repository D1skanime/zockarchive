---
quick_id: 261210-q8i
status: complete
---

# Restore non-destructive Phase 68 UAT environment

## Root cause and fix

The permanent Dev database already recorded `0161_metadata_learning`, but the
Hero branch did not include that Alembic script, so its normal startup could not
resolve the current database revision. The parked branch's script was verified
as revision `0161_metadata_learning` with direct parent `0160_add_owned_media_focus`.

The exact script is supplied only from the job temporary directory as a
read-only single-file bind mount at the standard Alembic path. `pgdp-dev` was
recreated on the existing `pgdp_default` network. No database command, data
migration, downgrade, stamp, reset, volume operation, production access, or
product-code change occurred.

## UAT environment

- Address: `http://127.0.0.1:3100`
- Login: use the existing ZA UAT credentials from the normal local UAT secret
  file. No credentials are copied into this report.
- Retained resources are recorded in `$TMPDIR/ki-uat-keep.txt`: `pgdp-dev`
  and the temporary read-only Alembic mount assets.

## Browser evidence

An authenticated Chromium inspection reached an existing Hero ROM at
3440x1308 and 390x844. The desktop image shows the sharp Hero fading softly
into its blurred continuation at the actual image edges; mobile remains
stacked and intact. Screenshots are retained only in the job temporary UAT
directory. No game, Hero selection, learning label, or media state changed.

The current Dev data offers no additional active WebM Hero without changing
media selection, so the Root must complete the requested static/WebM and full
viewport matrix during live UAT. This is an UAT limitation, not a product
claim.
