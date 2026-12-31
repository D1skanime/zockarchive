---
quick: 261231-0q0
status: complete
---
# Result

A scoped nested scan built `RomFile.file_path` relative to the narrowed filesystem handler. The write fence checks ownership again after file flush; the incomplete logical prefix made those same rows ambiguous, so the file transaction rolled back while the previously created ROM and metadata remained. New mapped scan files now retain the complete logical parent. Existing matching handler-relative file rows retain their IDs during reconciliation. No scan fence or conflict rule was relaxed.

A nested existing ROM with no file rows is marked for targeted reconciliation instead of being reused as complete. The completion checkpoint is bound only after required file publication succeeds; optional later media work retains its established completion behavior. Explicitly marked Switch update-package folders are distinguished from other nested game packages.

# Evidence and limits

A read-only bounded listing of mapping 9 revision 1, scope `Fear Effect 2`, found two child folders, each with one NSP and one NFO. An isolated temporary fixture using the actual filesystem handler produced two mapping-prefixed NSP file rows categorized game and update. Isolated SQLite probes used the actual conflict classifier: both correctly prefixed files yielded exact owner 11, while an additional owner remained a conflict. A separate SQLite reconciliation probe retained the existing file-row ID; its ROM owner was stubbed. An isolated guard probe accepted the newly inserted exact ID and rejected a foreign ID. Another SQLite probe marked a ROM without files for reconciliation and preserved reuse for a ROM with files. These are bounded technical probes, not a complete worker or MariaDB execution; no new permanent tests or suites were run. The orchestrator must deploy the exact committed stand for human Dev UAT.
