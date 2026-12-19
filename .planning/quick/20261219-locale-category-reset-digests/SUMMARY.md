---
id: 20261219-locale-category-reset-digests
status: complete
---

# Locale category-reset digest repair summary

The accepted category-reset feature added `download-category-reset` to the
`rom` namespace in every supported locale. The locale contract deliberately
hashes each complete normalized namespace, so its eighteen approved `rom`
digests are updated to those translated values without relaxing the contract.

`npm run test -- src/v2/config/project-locales.test.ts` passes (21 tests).
No product behavior, locale value, browser flow, or full test suite was
changed or run. The remaining full regression is owned by ki-run.
