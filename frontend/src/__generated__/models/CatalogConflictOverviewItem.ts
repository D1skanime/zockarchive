/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type CatalogConflictOverviewItem = {
    source: 'evidence' | 'identity' | 'contribution';
    id: string;
    kind: string;
    catalog_id: (string | null);
    provider: (string | null);
    platform: (string | null);
    provider_value: (string | null);
    member_count: (number | null);
    revision: number;
    review_status: string;
    observed_at: string;
    risk: 'potential' | 'unknown';
    risk_basis: 'confirmed_identity' | 'recorded_description_current_base' | 'unverified_effect';
    priority: number;
    reason: (string | null);
    base_generation_id: (number | null);
};
