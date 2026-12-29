/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ScanDecisionTarget } from './ScanDecisionTarget';
/**
 * Data-minimized decision evidence for one attempted provider result.
 */
export type ScanDecisionAttributionFacts = {
    decision_origin: 'ordinary' | 'personal' | 'community';
    open_reason?: (string | null);
    selected_target?: (ScanDecisionTarget | null);
};
