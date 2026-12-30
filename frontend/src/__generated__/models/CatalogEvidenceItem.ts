/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type CatalogEvidenceItem = {
    id: number;
    evidence_key: string;
    catalog_id: string;
    catalog_title: (string | null);
    platform: string;
    provider: string;
    provider_id: (string | null);
    source_namespace: (string | null);
    source_release: (string | null);
    review_reference_known: boolean;
    language: (string | null);
    region: (string | null);
    categories: Array<'provider_reference' | 'alternative_title' | 'region_context' | 'edition_context' | 'unknown'>;
    state: string;
    valid_from: (string | null);
    valid_until: (string | null);
    validity: 'valid' | 'invalid' | 'unknown';
    evidence_revision: number;
    review_status: string;
    review_revision: number;
    recorded_independent_sources: (number | null);
    unknown_source_records: number;
    retracted_evidence_key: (string | null);
};
