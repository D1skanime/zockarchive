/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ReviewEvidence } from './ReviewEvidence';
export type ReviewCandidate = {
    provider: string;
    provider_id: string;
    title: string;
    rank?: (number | null);
    reasons?: (Array<string> | null);
    independent_evidence_count?: (number | null);
    evidence_incomplete?: boolean;
    evidence?: Array<ReviewEvidence>;
};
