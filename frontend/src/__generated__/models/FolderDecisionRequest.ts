/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type FolderDecisionRequest = {
    decision: 'collection' | 'single_game' | 'later';
    fingerprint: string;
    generation: number;
    mapping_id: number;
    request_key: string;
    revision: number;
    run_id: string;
    work_id: number;
};
