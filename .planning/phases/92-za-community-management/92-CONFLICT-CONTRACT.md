# Conflict projection contract

Status: recorded evidence conflicts, independently reviewed identity candidates,
and explicitly marked description conflicts are available in one bounded overview. Missing direct conflict facts
must not be synthesized as resolved, risk-free, or as counts of remote installations.

A provider-reference collision candidate exists only when two distinct stable
catalog identities in the same generation contain the same explicit provider
namespace, provider ID and platform key. An identity-multiplicity candidate exists
only when one stable catalog identity in the generation contains two distinct
provider IDs in the same namespace and platform. A candidate is not automatically
an error: distinct editions, contexts or provider semantics may explain it. The
operator must see the concrete references and record an individual decision.

Construct candidate membership asynchronously in bounded transactions using the
immutable generation's existing identifiers. Retain generation, group identity,
member references, data age and progress. Increment counts only when a distinct
member is inserted; retries and context duplicates cannot inflate the count. Do
not maintain ID arrays in the frontend or materialize every conflict on a request.
Expose only completed projections, with pagination and individual detail pages.
The builder must pause after the generation becomes inactive, resume after rollback,
and never apply catalog changes or turn a candidate into a training label.

The overview binds a stable cursor to generation and filters and merges bounded
pages. Individual candidate assessments use the expected revision and record an
actor; they do not change identifiers. Remaining concerns include concurrent
builder behavior, legitimate provider-ID reuse across variants, delta generation
updates and storage cost. Direct impact, possible effects and unknown reach remain
separate from these candidates.

A description conflict requires a human reason and a differing active catalog
description for the same identity and locale. It retains the comparison generation
and blocks approval until a reasoned, revision-checked resolution. A subsequent
field edit retains the conflict. The overview keeps it visible after a generation
switch, so the recorded base must not be mistaken for the current generation.
