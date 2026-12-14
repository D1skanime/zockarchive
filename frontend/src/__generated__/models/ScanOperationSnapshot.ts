/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ScanOperationItemResult } from './ScanOperationItemResult';
import type { ScanOperationPlatform } from './ScanOperationPlatform';
import type { ScanOperationResultQuery } from './ScanOperationResultQuery';
import type { ScanOperationTotals } from './ScanOperationTotals';
export type ScanOperationSnapshot = {
    actionable_count?: number;
    actionable_samples?: Array<ScanOperationItemResult>;
    active_platform?: (ScanOperationPlatform | null);
    attempt_id: (string | null);
    cause_code?: (string | null);
    created_at: string;
    dispatch_pending: boolean;
    id: string;
    intentional_cancel: boolean;
    items?: Array<ScanOperationItemResult>;
    items_offset?: number;
    items_total?: number;
    job_id: string;
    next_action?: (string | null);
    platforms?: Array<ScanOperationPlatform>;
    query?: ScanOperationResultQuery;
    queue_condition?: 'available' | 'expired' | 'unavailable' | 'pending';
    queue_status?: (string | null);
    request_key: string;
    scan_stats?: Record<string, number>;
    state: 'accepted' | 'queued' | 'running' | 'stopping' | 'cancelled' | 'interrupted' | 'recovering' | 'blocked' | 'failed' | 'completed' | 'completed-with-warnings';
    totals?: ScanOperationTotals;
    updated_at: string;
    version: number;
};

