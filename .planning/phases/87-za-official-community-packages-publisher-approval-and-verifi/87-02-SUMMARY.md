# Plan 86-02 Summary

The protected Metadata Sources import section now makes the local versus official
choice explicit. Selecting the publisher package mode requires a detached
signature, submits the typed official request, and presents the server import
result. Generation rows localize the visible local/official trust status before
the existing activate or rollback action.

The curation status now includes whether the current authenticated administrator
may curate, so a publisher-owner restriction hides draft controls from other
administrators. New user-facing labels were added in all supported settings
locales.

The backend endpoint was unavailable at the configured local OpenAPI URL, so the
two affected generated model shapes were aligned manually with the backend schema
instead of claiming a successful code-generation run. Frontend typecheck and
production build passed afterwards. No tests or browser automation ran.
