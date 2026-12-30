/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type CatalogContributionDetail = {
    id: number;
    draft_id: number;
    catalog_id: string;
    namespace: string;
    generation_id: (number | null);
    field: string;
    locale: string;
    revision: number;
    review_status: string;
    rights_confirmed: boolean;
    public_context_confirmed: boolean;
    provenance: Record<string, string>;
    current_value: (string | null);
    proposed_value: (string | null);
    comparison_available: boolean;
};
