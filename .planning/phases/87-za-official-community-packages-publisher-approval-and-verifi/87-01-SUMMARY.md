# Plan 87-01 Summary

The catalog import boundary now keeps publisher trust configuration-derived.
Official packages still use the existing Ed25519 verifier over exact manifest
bytes before schema and shard processing. Local packages cannot stage or activate
over a namespace that has an official release. Failed imports leave existing
active generations unchanged.

Publisher curation may additionally be restricted by the deployment-owned
`METADATA_CATALOG_CURATION_OWNER_USERNAME` setting. It compares the authenticated
username at protected endpoints and does not embed a private user identifier.
No private key, signing operation, or new cryptographic implementation was added.

Static backend compilation passed. No tests, runtime deployment, external
provider request, database reset, or browser automation ran.
