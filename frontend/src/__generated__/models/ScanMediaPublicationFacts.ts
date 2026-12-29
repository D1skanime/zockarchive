/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
/**
 * Actual bounded media publication state, distinct from provider matching.
 */
export type ScanMediaPublicationFacts = {
    state: 'not_attempted' | 'published' | 'failed';
    outcome_codes?: Array<string>;
};
