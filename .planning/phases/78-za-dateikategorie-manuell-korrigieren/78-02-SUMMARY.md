# Plan 78-02 Summary

Each member in the prepared and component download-selection views now has a separate compact Edit action. It closes the download dialog and routes to the matching Files-tab row through the existing query-state pattern. It does not invoke member checkbox handlers, start a download, or change queue state. The Files navigator switches to All Files for a matching route target and outlines the target row.

Pre-UAT evidence: frontend typecheck and scoped Trunk format/check passed. No tests were added or run.
