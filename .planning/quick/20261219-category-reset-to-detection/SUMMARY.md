---
status: complete
---

# Category reset restores scanner detection

The existing null-category request remains the explicit Unassigned operation
used when a catalog manual is removed. The same protected endpoint now accepts
an optional `reset_to_detected` signal. Only that signal clears
`manual_download_category`, allowing the persisted scanner category to become
effective again after a refresh.

FilesTab sends the signal only from **Use automatic detection**. The category
dropdown still persists Unassigned as its own choice. No source file is read,
copied, moved or hashed by either operation.

Focused Trunk formatting/checking, backend compilation with a temporary Python
bytecode cache, frontend typecheck and production build pass. No tests were
added or run. Root owns the prescribed `ki-run uat` deployment and browser
verification. No Portainer permission change, alternate deployment path or
agent browser run is required.
