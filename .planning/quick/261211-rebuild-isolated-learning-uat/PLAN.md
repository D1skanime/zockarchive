---
quick_id: 261211-rebuild-isolated-learning-uat
title: Rebuild retained isolated manual-learning UAT
status: complete
---

# Rebuild retained isolated manual-learning UAT

1. Document the verified loss: the job cleanup removed the unregistered UAT
   Compose project, volumes and temporary directory; no prior state can be
   restored safely.
2. Build a fresh, synthetic-only Compose project on port 3314 with isolated
   database, Valkey, network, library and media. Keep the distinct UAT cookie
   names and copy only authorised provider keys without emitting or committing
   secret values.
3. Seed reproducible manual-learning fixtures, including the normal local
   LaunchBox two-candidate case and bounded real-provider cases. Register the
   project, resources and temp directory in the supported keep file before
   handoff, then document the fresh baseline and human UAT steps.

## Acceptance criteria

- No Dev/production database, library, media, identity or configuration is
  reused or mutated.
- The UAT stack is reachable at `http://127.0.0.1:3314` and uses its own
  session/CSRF cookie names.
- Fixture rows make manual exact reuse, similar ranking, correction/retraction,
  source-context conflict, platform isolation and local two-candidate comparison
  reproducible.
- The cleanup cause and future keep registration are documented without secrets.
