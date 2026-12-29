# Intelligence review operations

The Intelligence Center lists mapped game cases derived from captured scan
decisions. The status and qualitative priority support review, not a model
quality claim. Provider-qualified candidates, local event references and
catalog/model versions are shown when their provenance is available and the
operator can see it. A rank is not a probability. A case without a plausible
candidate is distinct from a diagnostic that could not be captured.

Scans carry bounded review facts through ROM persistence into the game completion
checkpoint and diagnostic outbox. A candidate-free reason requires an actual
compatible-candidate miss; unavailable learning state remains unavailable.
Media publication may reload the catalog ROM, but the scan's task-local
completion carries its bounded facts to the final same-ROM checkpoint.

The displayed review status is resolved from current manual learning events,
while the original scan decision and its history remain unchanged. The case
detail separately reports recorded provider observations for the latest stored
evaluation; a local learning candidate miss is not a provider-search outcome.
When the actual query was not recorded, the interface says so. Provider images
are not fetched by review list or detail reads.

The Dev examples Asterix, Darkwing Duck and Monster Max share `(Germany)-d1sk`.
The three named Dev games provide only one confirmed provider assignment; this
is insufficient evidence that the suffix is irrelevant. Some saved earlier
LaunchBox observations reported a no-match, while the later QUICK observations
say selected but not invoked. No actual query string was recorded. The regular
name-parser path would retain the suffix and preceding region tag for these
filenames, but that alone does not establish why any earlier lookup missed.
Future Active Learning work must assess additional independent game identities,
confirmed provider targets and counterexamples, retain region/edition evidence,
and require explicit validation before any normalization or community release.

Search, platform, period, status, model version, problem group, sorting and
pagination run on the server. The 50/100-row page limit does not limit the
number of matching cases. Daily summaries count observations; compacted older
observations retain their timestamp, model and identity but not their previous
detail payload. A manual match or correction uses the existing matching dialog;
a local link is withdrawn through its existing revocation operation. Local
learning evidence and community catalog provenance remain separate.

To reserve cases, choose individual cases or all current filter matches, wait
for the server to prepare the selection, inspect its bounded preview and confirm.
The action only marks cases for review; it does not create training labels.
Changes to selected cases, their pending diagnostics or their current authority,
and changed permissions invalidate the snapshot. Unrelated projection updates
do not invalidate explicit selections. Filter-wide selections additionally check
for new matches; pending work that could enter the filter must be resolved first.
Create a new selection after such a conflict. Undo
only removes reservations that still belong to that selection and have not
changed since the reservation. The result reports conflicts; a partially
finished operation does not imply that every case was changed.

The low-priority scheduled worker handles at most 100 selection cases per run,
in addition to bounded diagnostic projection and compaction. A growing backlog
or the absence of its worker delays availability. Failed or overwritten
capture facts cannot be reconstructed: administrators can see the missing
count, and projection freshness is not represented as model quality. No
production or long-running load capacity is implied by the small synthetic
measurements. Dedicated approval and measurement are still required for
100,000/500,000-case runs. Scan quality, model comparisons, training and model
management belong to the following stages.
