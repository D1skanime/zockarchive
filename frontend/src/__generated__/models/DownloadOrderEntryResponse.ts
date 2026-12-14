/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadOrderAttemptResponse } from './DownloadOrderAttemptResponse';
export type DownloadOrderEntryResponse = {
    attempts: Array<DownloadOrderAttemptResponse>;
    durable_bytes: number;
    expected_bytes: number;
    id: string;
    ordinal: number;
    plan_entry_id: number;
    status: string;
    verified_bytes: number;
};

