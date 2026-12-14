/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type StorageMappingRemovalConsequencesSchema = {
    cancels_mapping_work_at_safe_boundaries?: boolean;
    mapping_id: number;
    mapping_revision_invalidated: boolean;
    mapping_version: number;
    platform_id: number;
    preserves_metadata?: boolean;
    preserves_play_history?: boolean;
    preserves_saves?: boolean;
    preserves_states?: boolean;
    retained_visible_unreachable_catalog_count: number;
    source_immutable?: boolean;
};

