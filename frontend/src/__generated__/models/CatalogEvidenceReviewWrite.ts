/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type CatalogEvidenceReviewWrite = {
    expected_generation: number;
    expected_projection: number;
    expected_evidence_revision: number;
    expected_review_revision: number;
    status: 'in_review' | 'approved' | 'rejected' | 'withdrawal_requested';
    reason: string;
};
