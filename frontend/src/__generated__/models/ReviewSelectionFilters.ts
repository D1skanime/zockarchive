/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
export type ReviewSelectionFilters = {
    search?: string;
    platform_id?: (number | null);
    start?: (string | null);
    end?: (string | null);
    status?: ('open' | 'uncertain' | 'conflict' | 'confirmed' | 'revoked' | 'recognized' | null);
    model_version?: (string | null);
    group?: (string | null);
    last_scan?: boolean;
};
