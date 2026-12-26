---
quick_id: 261226-n6r
status: complete
---

# Quick task summary: Repair Schema-2 context matching and multi-provider references

Legacy Schema-2 evidence now reads a packed `original_context.title` through
the same bounded parser as the scan source. Parsed protected facts fill omitted
legacy fields, while an explicitly supplied region, language, serial, edition,
or sequel still has to agree or the evidence is rejected.

New operator exports write this structured context symmetrically. The exact
Community projection now accepts several provider-qualified IDs for one catalog
identity, preserving one target per provider namespace for the existing
by-ID adapters. Different catalog identities or conflicting IDs inside one
provider namespace still remain an ambiguous open decision.

Focused compileall, Scoped Trunk, source-size, and whitespace checks passed.
No tests, provider calls, scans, database changes, NAS access, media writes, or
browser automation ran. Root retains the isolated repeat scan and browser UAT.
