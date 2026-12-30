/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CatalogIdentifierReviewInput } from './CatalogIdentifierReviewInput';
export type CatalogContributionReview = {
    expected_revision: number;
    identifier_review?: (CatalogIdentifierReviewInput | null);
    action: 'start_review' | 'approve' | 'request_changes' | 'reject' | 'withdraw' | 'mark_conflict' | 'resolve_conflict';
    reason?: (string | null);
};
