---
phase: quick
plan: 261230-4bl
status: complete
---

# Host contract regression

The retained host-contract log identifies the `frontend/package.json` tooling fingerprint as the sole new failure. Quick 261230-45t had appended the OpenAPI barrel splitter to the frozen `generate` command. The package file has been restored to its exact pre-regression contents; the host contract and its tests were not changed.

The bounded generated barrels and splitter remain. The frontend architecture now tells maintainers to run the splitter explicitly after generation, since package scripts are frozen. The current index and two barrels have 7, 305 and 208 lines. A static calculation matches the existing package fingerprint; scoped Trunk checks pass. No tests or test suites were run, and the complete host-contract job was not rerun before UAT.
