/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * Bounded, server-owned selection of a scan operation result page.
 */
export type ScanOperationResultQuery = {
    include_items?: boolean;
    limit?: number;
    offset?: number;
    outcome?: 'all' | 'action-required' | 'unidentified' | 'failed' | 'warning' | 'completed' | 'indexed' | 'skipped';
    platform_id?: (number | null);
    search?: (string | null);
};

