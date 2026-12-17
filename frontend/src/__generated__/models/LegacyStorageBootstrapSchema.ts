/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { LegacyStorageBootstrapMappingSchema } from './LegacyStorageBootstrapMappingSchema';
import type { StorageRootSchema } from './StorageRootSchema';
export type LegacyStorageBootstrapSchema = {
    created_platform_count: number;
    existing_platform_count: number;
    mappings: Array<LegacyStorageBootstrapMappingSchema>;
    storage_root: StorageRootSchema;
};

