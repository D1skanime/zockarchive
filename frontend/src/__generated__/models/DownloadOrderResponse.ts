/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { DownloadOrderEntryResponse } from './DownloadOrderEntryResponse';
export type DownloadOrderResponse = {
    entries: Array<DownloadOrderEntryResponse>;
    id: string;
    manifest_id: string;
    mode: string;
    rom_id: number;
    rom_name: string;
    status: string;
};
