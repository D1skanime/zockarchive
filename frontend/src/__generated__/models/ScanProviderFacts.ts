/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type ScanProviderFacts = {
    cached?: (boolean | null);
    invoked: boolean;
    is_identifying?: boolean;
    requests: number;
    state: 'no_request' | 'cached' | 'matched' | 'no_match' | 'failed' | 'requested';
};

