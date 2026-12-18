/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadOrderAttemptResponse } from './DownloadOrderAttemptResponse';
export type DownloadOrderEntryResponse = {
    attempts: Array<DownloadOrderAttemptResponse>;
    download_category: string;
    destination: string;
    durable_bytes: number;
    error_code: (string | null);
    expected_bytes: number;
    id: string;
    kind: string;
    ordinal: number;
    observed_bytes: number;
    part_count: (number | null);
    part_ordinal: (number | null);
    plan_entry_id: string;
    status: string;
    verified_bytes: number;
};
