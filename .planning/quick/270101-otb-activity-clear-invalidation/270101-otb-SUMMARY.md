---
status: complete
---

# Activity clear invalidation

Socket stop, disconnect and REST device clear share a publisher. Public ROMs
retain the existing clear payload; deleted or non-public ROMs cause an
identity-free invalidation, prompting clients to reload the authorized REST
projection. No correction or suppression guard was opened.

An isolated mocked publisher probe passed for both payloads. Python compilation,
`git diff --check` and targeted Trunk checks passed. The frontend typecheck was
retried with a larger Node heap after the default heap was exhausted. No durable
tests were added. Browser verification remains with the operator.
