/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type LegacyMigrationResultSchema = {
    legacy_fallback_enabled?: boolean;
    mapping_id: number;
    mapping_version: number;
    migration_id: number;
    migration_version: number;
    platform_id: number;
    reconnected_catalog_count: number;
    source_immutable?: boolean;
    state: string;
    storage_root_id: number;
    unmatched_catalog_count: number;
};

