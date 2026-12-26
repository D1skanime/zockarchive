---
id: 261226-vla
status: in_progress
---

# Integrate current main and verify official package trust

1. Merge current `main` into `ki/za-261226-da48`, resolve only the competing
   Phase 86 planning identity by preserving the merged main history and moving
   this job's artifacts to an unused phase number.
2. Keep the publisher-signature implementation, correct the owner-restriction
   user-facing wording, and verify the integrated static build.
3. Use a fully isolated temporary ZA harness with separate database, cache,
   media and generated ephemeral Ed25519 key material to exercise valid signed
   import/activation, tampered manifest and shard rejection, wrong-key rejection,
   local/official separation, and owner/role endpoint boundaries.
4. Record the exact tested commit and outcome in the required job evidence file.
