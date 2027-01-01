---
phase: quick
plan: 270101-3hi
status: complete
---

# Reduce oversized changed backend modules

Extract cohesive responsibilities from the thirteen reported modules, preserving public imports, route registration, transaction boundaries, lock ordering, and existing runtime behavior. Keep moved code in small domain modules and update architecture documentation for structural changes. Check file sizes, static lint and compilation; do not add tests or run suites. Preserve the accepted UAT evidence subject to any changes affecting its validity.
