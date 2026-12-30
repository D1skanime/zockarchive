/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type CatalogConflictFacts = {
    source_key: string;
    generation_id: number;
    projection_version: number;
    revision: number;
    catalog_id: (string | null);
    recorded_member_count: (number | null);
    comparison_generation_id: (number | null);
    possible_local_link: (boolean | null);
    can_analyze_local: boolean;
    source_updated_at: string;
    calculated_at: string;
    downstream_reach: string;
};
