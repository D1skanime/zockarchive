---
status: human_needed
---
# Phase 82 Verification

Technical implementation is complete for the bounded asynchronous staging and
protected operator controls. Backend compilation, frontend typecheck and build
passed. The central Portainer adapter restarted the canonical retained-data
stack and `pgdp-dev` reported application startup complete.

Root live UAT remains required. No browser automation was run by this job.

## Root UAT

1. In Settings, Metadata Sources, select the fictional `manifest.json` and its
   matching `entries-00001.jsonl` from the declared fixture directory, then
   upload. Confirm queued/running/staged state and that the generation shows
   local trust, namespace and source before activation.
2. Activate the staged generation, open one linked existing game, change the
   UI locale, and confirm localized catalog provenance and local override
   precedence.
3. With developer curation enabled for the Dev deployment, enter one existing
   ROM id and a fictional title, create the draft, then download its local
   manifest. Confirm no provider text, paths or personal data appear.
4. Confirm the same paths on a narrow viewport. Test a malformed fixture,
   ambiguous identity, rollback and offline behavior without calling external
   metadata providers.
