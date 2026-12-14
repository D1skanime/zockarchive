/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type LegacyDetectionResultSchema = {
    authorizes_legacy_reads?: boolean;
    completed_at: (string | null);
    created_at: string;
    expired: boolean;
    expires_at: string;
    id: number;
    lower_bound: boolean;
    observed_bytes: number;
    observed_files: number;
    observed_mapping_id?: (number | null);
    observed_mapping_version?: (number | null);
    platform_id: number;
    proposed_relative_path?: (string | null);
    safe_problem_code?: (string | null);
    selectable: boolean;
    source_immutable?: boolean;
    state: 'detected' | 'manual_mapping_required' | 'empty' | 'unreadable' | 'unreachable' | 'unsafe' | 'conflict';
    storage_root_id: number;
    version: number;
};

