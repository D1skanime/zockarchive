# Job 270101-ac35: catalog reader and cache protection

**Review scope: package 1 of six protection packages. This job does not deliver the reversible collection correction.** The operator approved this narrower scope in the job conversation after the original assignment was split. This is a technical intermediate deliverable; human UAT, central regression and final approval are separate and have not been granted by this document.

The operator's direction for this job was: “Führe im laufenden Auftrag 270101-ac35 ausschliesslich Paket 1 weiter: erforderliche Lesezugriffe und Caches für die spätere reversible Sammeleintragskorrektur erfassen, abdecken und nachweisen.” The same message approved splitting catalog protection into six packages and instructed that the remaining packages not be started in this job.

Package 1 covers selected public and physical catalog readers and caches, with isolated synthetic evidence and the limits recorded in the [reader handoff](../.planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-READER-HANDOFF.md) and [verification](../.planning/phases/95-za-r-cknehmbare-korrektur-alter-sammeleintr-ge/95-VERIFICATION.md). Both correction and suppression guards remain closed. Normal visibility remains the intended contract; documented limitations include cache publication races, session identity and cross-database concurrency.

The approved order of the remaining protection packages is: (2) ROM, scan, source and insert fences; (3) collections and user relationships; (4) files, components and media; (5) assets and operational history; (6) cross-database integration and handoff. These packages are not completed by this job.

Preview, explicit execution, reuse and duplicate avoidance, recovery and undo require a later correction API assignment, followed by a separate v2 interface and isolated UAT assignment. They are not implemented or available for live acceptance in this intermediate job. No actual inventory correction, release or merge is authorized by the scope decision.
