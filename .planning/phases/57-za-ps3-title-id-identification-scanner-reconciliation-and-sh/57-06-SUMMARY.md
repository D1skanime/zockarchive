# Plan 57-06 Summary

Added a Dreamcast-only flat-archive grouping rule. It requires same base text,
same archive extension, and exactly Disc 1 through Disc N; optional Track
suffixes remain part of the physical source member. Grouped members reuse the
ordinary ROM-file scanner and stay individually downloadable. Grouped source
hashes are combined deterministically so later source renames can use the
existing missing/hash reassociation path.

The Disc 1 source remains the catalog path. This preserves a pre-existing
canonical Disc 1 entry and avoids inventing a virtual source path. A historical
separate Disc 2 catalog entry is intentionally retained as missing rather than
being automatically merged, because source-level grouping cannot prove that
its user history, media, or metadata belongs to the canonical row.

Verification was restricted to static gates. No production data was changed.
