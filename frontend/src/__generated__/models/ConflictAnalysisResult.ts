/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type ConflictAnalysisResult = {
    state: 'queued' | 'running' | 'ready' | 'stale' | 'failed';
    group_id?: (string | null);
    generation_id?: (number | null);
    projection_version?: (number | null);
    revision?: (number | null);
    identities?: (number | null);
    possible_local_links?: (number | null);
    recorded_catalog_evidence?: (number | null);
    possible_scan_case?: (boolean | null);
    downstream_reach?: (string | null);
    snapshot_started_at?: (string | null);
    calculated_at?: (string | null);
};
