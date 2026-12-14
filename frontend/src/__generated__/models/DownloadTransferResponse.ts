/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadTransferEventResponse } from './DownloadTransferEventResponse';
import type { DownloadTransferItemResponse } from './DownloadTransferItemResponse';
export type DownloadTransferResponse = {
    attempt_no: number;
    ended_at: (string | null);
    events: Array<DownloadTransferEventResponse>;
    id: string;
    items: Array<DownloadTransferItemResponse>;
    last_activity_at: string;
    manifest_id: string;
    mode: string;
    observed_bytes: number;
    parent_session_id: (string | null);
    result?: (string | null);
    rom_id: number;
    schema_version?: number;
    selected_bytes: number;
    selected_items: number;
    started_at: string;
    status: string;
};

