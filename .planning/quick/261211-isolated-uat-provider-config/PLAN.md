---
quick_id: 261211-isolated-uat-provider-config
title: Complete isolated learning UAT provider configuration
status: complete
---

# Complete isolated learning UAT provider configuration

1. Identify only provider settings that are active in the existing Dev runtime,
   without exposing values, and compare the isolated Compose topology to ensure
   it retains its separate database, Valkey, volumes, and library.
2. Transfer only the necessary provider settings into an ignored UAT-only
   environment file under the retained job temporary directory. Keep the local
   LaunchBox fixture deterministic and document the explicit switch for live
   provider smoke checks.
3. Restart only the isolated Compose project, perform one bounded scanner or
   provider smoke check against expendable UAT cases, and record results,
   controls, and the retained UAT instructions without secrets.

## Acceptance criteria

- The isolated UAT app can use the required configured providers without
  sharing Dev or production storage, network targets, or credentials files.
- The local LaunchBox fixture remains the reproducible learning source.
- One bounded live-provider smoke check uses only expendable synthetic UAT
  records and no mass metadata or media fetch.
- No secret is committed, logged, or included in the quick artifacts.
