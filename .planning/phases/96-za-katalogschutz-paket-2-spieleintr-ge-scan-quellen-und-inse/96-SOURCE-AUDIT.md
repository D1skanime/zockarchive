# Phase 96 source coverage audit

| Source | Item | Coverage |
|---|---|---|
| GOAL | Source identity, game entry and absent-row insert coordination | 96-01, 96-02 |
| GOAL | Quick scan, retry, finalization, current revalidation and independent source | 96-02, 96-03 |
| GOAL | Isolated fixture, deterministic order, rollback, conflict and reproducible UAT | 96-01, 96-03 |
| REQ CAT2-01 | Canonical source fence and participating writers | 96-01, 96-02 |
| REQ CAT2-02 | Scan races and independent sources | 96-02, 96-03 |
| REQ CAT2-03 | Isolated evidence and handoff | 96-03 |
| RESEARCH | No separate research artifact; existing Phase 94 contract and Phase 95 reader handoff are the established internal patterns | 96-01, 96-02, 96-03 |
| CONTEXT | Preflight before implementation and honest inventory | 96-01 |
| CONTEXT | Guards closed, deferred packages and no real data, browser, new permanent tests or full suite | all plans |
| CONTEXT | Wave reports, Storybook count, fresh executors and previous wave context | all plans and phase orchestrator |
| CONTEXT | Documentation, decomposition and reproducible isolated UAT | 96-01, 96-02, 96-03 |

Deferred packages 3-6, activation, UI and correction workflow are outside this phase. The conversion filesystem window described below remains uncovered. The executors must report any discovered unsupported boundary rather than represent it as completed evidence.

## Conversion writer review

`promote_single_file_to_folder` is reached by manual, screenshot, soundtrack and
user mutation routes. `convert_rom_to_folder` now reserves old and proposed
logical identities and the stored physical identity before the ROM lock. It
rechecks the pre-move source snapshot and destination ownership. Owned sessions
use READ COMMITTED; supplied sessions must meet the existing fence contract.
The filesystem move still precedes the transaction and can be observed by a
scan. Rollback is best effort, and this window is not covered by the source
fence or prior race evidence. Both catalog guards remain closed.
