/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type ReviewHistoryItem = {
    id: number;
    operation_id: string;
    observed_at: string;
    model_version: (string | null);
    compacted: boolean;
    level: (string | null);
    origin: (string | null);
    diagnostic_unavailable: (string | null);
    reasons: (Array<string> | null);
};
