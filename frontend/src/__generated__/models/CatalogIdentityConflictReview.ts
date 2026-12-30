/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type CatalogIdentityConflictReview = {
    expected_revision: number;
    outcome: CatalogIdentityConflictReview.outcome;
    rationale: string;
};
export namespace CatalogIdentityConflictReview {
    export enum outcome {
        CONFIRMED = 'confirmed',
        NOT_CONFLICT = 'not_conflict',
    }
}
