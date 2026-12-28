/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ReviewCandidate } from './ReviewCandidate';
import type { ReviewCatalogVersion } from './ReviewCatalogVersion';
import type { ReviewTarget } from './ReviewTarget';
export type ReviewDecision = {
    level?: ('exact' | 'suggestion' | 'open' | null);
    model_version?: (string | null);
    catalog_versions?: (Array<ReviewCatalogVersion> | null);
    catalog_versions_truncated?: (boolean | null);
    index_version?: (number | null);
    origin?: (string | null);
    reasons?: (Array<string> | null);
    candidate_count?: (number | null);
    ranked_candidate_count?: (number | null);
    candidate_details_truncated?: (boolean | null);
    target?: (ReviewTarget | null);
    rank_separation?: (number | null);
    candidates?: (Array<ReviewCandidate> | null);
    diagnostic_unavailable?: (string | null);
    details_unavailable?: (string | null);
};
