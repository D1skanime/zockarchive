/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type CatalogPackageHistoryItem = {
    generation_id: number;
    namespace: string;
    release_id: string;
    release_sequence: number;
    package_type: string;
    state: string;
    created_at: string;
    publisher: (string | null);
    signature_status: string;
    manifest_digest: string;
    base_manifest_digest: (string | null);
    entry_count: number;
};
