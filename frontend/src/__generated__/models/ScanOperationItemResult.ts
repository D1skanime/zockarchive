/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ScanDecisionAttributionFacts } from './ScanDecisionAttributionFacts';
import type { ScanInventoryFacts } from './ScanInventoryFacts';
import type { ScanMediaPublicationFacts } from './ScanMediaPublicationFacts';
import type { ScanOperationPlatform } from './ScanOperationPlatform';
import type { ScanProviderFacts } from './ScanProviderFacts';
export type ScanOperationItemResult = {
    id: number;
    target_key: string;
    mapping_id: number;
    expected_revision: number;
    relative_path: string;
    provider: string;
    outcome: 'indexed' | 'completed' | 'warning' | 'failed' | 'skipped';
    result?: 'unidentified' | 'failed' | 'warning' | 'completed' | 'indexed' | 'skipped';
    cause_code?: (string | null);
    attempt_id: string;
    platform?: (ScanOperationPlatform | null);
    inventory?: (ScanInventoryFacts | null);
    provider_execution?: (ScanProviderFacts | null);
    decision_attribution?: (ScanDecisionAttributionFacts | null);
    media_publication?: (ScanMediaPublicationFacts | null);
};
