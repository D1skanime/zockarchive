/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type FolderReviewCase = {
    affected_cases: Array<number>;
    affected_cases_truncated: boolean;
    decision?: (string | null);
    decision_id?: (number | null);
    defer_allowed: boolean;
    entries: number;
    fingerprint: string;
    has_directories: boolean;
    identity_conflicts?: string;
    reason: string;
    region_conflicts?: string;
    relative_path: string;
    work_id: number;
};
