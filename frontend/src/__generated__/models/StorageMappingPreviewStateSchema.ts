/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { StorageRootHealthSchema } from './StorageRootHealthSchema';
export type StorageMappingPreviewStateSchema = {
    budget_reason?: ('time_budget' | 'entry_budget' | null);
    error_code?: (string | null);
    health: StorageRootHealthSchema;
    lower_bound: boolean;
    mapping_id: number;
    mapping_version: number;
    observed_bytes: number;
    observed_directories: number;
    observed_files: number;
    problems?: Record<string, number>;
    stale: boolean;
    state: 'pending' | 'partial' | 'complete';
    timestamp?: (string | null);
};

