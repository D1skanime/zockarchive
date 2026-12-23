/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadOrderAttemptResponse } from './DownloadOrderAttemptResponse';
export type DownloadOrderEntryResponse = {
    id: string;
    plan_entry_id: string;
    ordinal: number;
    destination: string;
    download_category: string;
    kind: string;
    part_ordinal: (number | null);
    part_count: (number | null);
    expected_bytes: number;
    status: string;
    observed_bytes: number;
    durable_bytes: number;
    verified_bytes: number;
    error_code: (string | null);
    attempts: Array<DownloadOrderAttemptResponse>;
};
