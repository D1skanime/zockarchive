---
quick_id: 261211-tr7
status: complete
---

# Quick Task 261211-tr7: LaunchBox exact-learning local fallback

## Result

The review finding was valid. A failed learned exact-ID lookup returned early,
although LaunchBox local XML can only be searched through the normal name-based
`get_rom` route. The early return is removed. Valid learned remote IDs still
return directly; unavailable or invalid learned IDs now continue through the
existing normal lookup and can resolve from local XML without a remote cache.

## Verification

- Scoped `py_compile` passed with a disposable pycache directory.
- Scoped `trunk check` passed.
- Static handler review confirms `get_rom_by_id` is remote-only while `get_rom`
  first queries `LocalSource`.
- The retained UAT page at `http://127.0.0.1:3314` served the ZockArchive UI.
  No browser executable is installed in this Linux execution environment, so
  browser interaction was not claimed. No tests, test suite, external provider
  call, or runtime-data change occurred.
