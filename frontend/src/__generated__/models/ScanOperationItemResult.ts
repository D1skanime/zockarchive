/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ScanInventoryFacts } from './ScanInventoryFacts';
import type { ScanOperationPlatform } from './ScanOperationPlatform';
import type { ScanProviderFacts } from './ScanProviderFacts';
export type ScanOperationItemResult = {
    attempt_id: string;
    cause_code?: (string | null);
    expected_revision: number;
    id: number;
    inventory?: (ScanInventoryFacts | null);
    mapping_id: number;
    outcome: 'indexed' | 'completed' | 'warning' | 'failed' | 'skipped';
    platform?: (ScanOperationPlatform | null);
    provider: string;
    provider_execution?: (ScanProviderFacts | null);
    relative_path: string;
    result?: 'unidentified' | 'failed' | 'warning' | 'completed' | 'indexed' | 'skipped';
    target_key: string;
};

