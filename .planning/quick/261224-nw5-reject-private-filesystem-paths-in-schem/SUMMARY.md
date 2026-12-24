---
quick_id: 261224-nw5
job_id: 261224-3ae8
status: complete
completed: 2026-12-24
commit: 7b29c2565
---

# Reject private filesystem paths in schema-2 community evidence imports

## Delivered

- Added the shared `is_private_filesystem_path` predicate to the package
  contract. It recognizes absolute POSIX paths, Windows drive paths with a
  separator, and UNC paths without treating ordinary colon-containing titles
  as paths. Follow-up quick task 261224-o1r corrected its UNC alternative to
  match the normal two-leading-backslash form.
- Applied the predicate to schema-2 learning evidence model validation before
  the package importer can stage entries. Original context, aliases, and
  provenance are all covered.
- Reused the same predicate at the private curation export boundary, removing
  its duplicate regular expression.

## Verification

- Focused `python3 -m compileall` passed using a temporary bytecode cache.
- Scoped `trunk check` passed after its formatting fixes.
- `git diff --check` passed.
- No tests, browser automation, provider calls, runtime services, databases,
  Docker, NAS, deployment, merge, push, or release actions ran.

## Documentation

No architecture-document update was needed. The package-model docstrings now
state the portability boundary at the responsible import contract.
