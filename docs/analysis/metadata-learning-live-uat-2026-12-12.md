# Metadata-learning live UAT, 2026-12-12

The Phase 72 live UAT exercised an isolated Windows scan with a local
LaunchBox XML fixture. It used only deliberate manual confirmations made in the
browser. No production data, external catalog lookup, direct learning-table
write, or scan-created label was used as training evidence.

The accepted behavior is deliberately narrow:

- a retained, provider-qualified exact source context can resolve through the
  normal provider validation path during a later quick scan;
- a spelling-related but non-exact context remains a manual-match suggestion,
  with localized independent-context and positive-evidence reasons, rather than
  an automatic assignment;
- explicit base-game, sequel, edition, serial, and unrelated-title contexts
  remain open when they are not supported by the protected original context;
- an explicit unmatch retracts that ROM context. Later exact-like and
  generalized contexts do not reuse the withdrawn evidence or create a new
  label from an earlier automatic result.

The proof covers the local LaunchBox fixture and the described browser flow. It
does not claim a production accuracy, error rate, latency, or all-provider
coverage at 100,000 records. The disposable synthetic scale measurement documents
the bounded retrieval design separately in
`docs/analysis/learning-scan-synthetic-measurement.md`; it is not a substitute
for this UAT or a production-quality claim.
