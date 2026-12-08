---
quick_id: 261208-nfv
status: complete
---

# Summary

- Extracted local and remote LaunchBox image candidate discovery into
  `local_images.py`, preserving the media-module facade used by the handler and
  existing focused imports.
- Kept local `Banner` enumeration in the extracted candidate categories, so the
  existing Hero projection continues to receive mirrored Banner media.
- Reduced `media.py` from 681 to 303 lines and recorded the ownership boundary
  in the backend architecture documentation.

## Verification

- Scoped Trunk check passed for both extracted modules.
- Both modules passed `py_compile` with a temporary bytecode cache.
- No tests or test suites were added or run before live UAT.
