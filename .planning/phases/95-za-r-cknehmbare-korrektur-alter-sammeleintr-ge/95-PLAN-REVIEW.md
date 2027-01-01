# Phase 95 planning review

Status: blocked on scope split. The five DRAFT files are unapproved preliminary work and must not be executed as plans.

Independent review found unconditional visibility and ROM fence guards without a concrete activation contract, incomplete reader/writer and dialect coverage, unspecified insertion fences and crash recovery, and insufficient reproducible wave checks and runtime links. Phase 94 explicitly leaves these boundaries open. Bundling their completion with the correction state machine, API and UI cannot be specified responsibly in eight executable plans before the coverage inventory.

Proposed follow-up assignments: (1) inventory and close reader, writer, insert, isolation and dialect coverage, keeping guards closed; split readers and writers further if inventory exceeds eight plans; (2) implement revision-bound preview, durable execution and undo with recovery and API on the proven foundation; (3) implement v2 UI, stories and isolated UAT. This is a proposed scope decision, not an assertion of completed implementation or verification.
