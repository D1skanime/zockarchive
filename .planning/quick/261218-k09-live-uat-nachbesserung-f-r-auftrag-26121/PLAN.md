---
quick_id: 261218-k09
job_id: 261218-2915
phase: 77
scope: live-uat-remediation
---

# Quick plan: Live-UAT remediation for download preparation

1. Pass the persisted prepared selection through the existing PC download
   composite, so the dialog always renders localized download groups, counts,
   byte totals, and initially collapsed members.
2. Make catalog-manual removal clear only the persistent manual category for
   that source file. It must refresh the ROM and never delete source bytes.
3. Use the approved existing Dev stack and its regular scanner to add uniquely
   named, harmless UAT fixture games. Record IDs, URLs, file sizes, source
   provenance, and safe incremental-change commands for Root UAT.

## Verification

No tests will be added or started before UAT. Run the frontend typecheck and
production build, inspect the changed data flow and persistent category route,
and exercise the requested desktop/mobile browser paths in the existing Dev
stack only. No new container, database, or production mutation is permitted.
